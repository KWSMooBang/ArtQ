"""Culture Portal (data.go.kr B553457 공연전시정보) client.

Verified against the live API: the service is **XML-only** (requesting `_type=json`
returns HTTP 406), so responses are parsed as XML from the standard data.go.kr
envelope `response.body.items.item[]`. The `period2` operation returns nationwide
exhibition/performance listings including coordinates (`gpsX`/`gpsY`).

XML extraction is a pure staticmethod (`parse_list`) for network-free unit testing.
"""

import logging
from datetime import date, datetime
from xml.etree import ElementTree as ET

import httpx

from app.integrations.base import RawRecord
from app.integrations.http import get_with_retry

logger = logging.getLogger(__name__)

_DATE_FORMATS = ("%Y%m%d", "%Y-%m-%d", "%Y.%m.%d")


def parse_portal_date(value: str | None) -> date | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


class CulturePortalClient:
    source_name = "culture_portal"
    BASE_URL = "https://apis.data.go.kr/B553457/cultureinfo"
    ENDPOINT = "period2"

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        endpoint: str | None = None,
        rows: int = 100,
        max_pages: int = 300,
        client: httpx.AsyncClient | None = None,
    ):
        self.api_key = api_key
        self.base_url = (base_url or self.BASE_URL).rstrip("/")
        self.endpoint = endpoint or self.ENDPOINT
        self.rows = rows
        self.max_pages = max_pages
        self._client = client

    @staticmethod
    def parse_list(xml_text: str) -> list[RawRecord]:
        """Extract <item> elements from a data.go.kr XML envelope into flat dicts."""
        root = ET.fromstring(xml_text)
        records: list[RawRecord] = []
        for item in root.findall(".//items/item"):
            record: RawRecord = {child.tag: (child.text or "").strip() for child in item}
            records.append(record)
        return records

    @staticmethod
    def parse_total_count(xml_text: str) -> int | None:
        """Read <totalCount> from the envelope, if present."""
        root = ET.fromstring(xml_text)
        text = root.findtext(".//totalCount")
        if text and text.strip().isdigit():
            return int(text.strip())
        return None

    async def fetch(self) -> list[RawRecord]:
        # NOTE (verified against the live API): this endpoint's page parameter is
        # `PageNo` (capital P) — the documented lowercase `pageNo` is silently ignored
        # (every page returns the same first 10). It also ignores numOfRows and returns
        # a fixed ~10 items/page, so pagination is driven by <totalCount> / empty page.
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(timeout=30.0)
        records: list[RawRecord] = []
        total: int | None = None
        try:
            for page in range(1, self.max_pages + 1):
                params = {
                    "serviceKey": self.api_key,
                    "PageNo": page,
                    "numOfRows": self.rows,
                }
                try:
                    resp = await get_with_retry(
                        client, f"{self.base_url}/{self.endpoint}", params
                    )
                except Exception:
                    if records:
                        logger.warning(
                            "culture_portal: page %d failed after retries; "
                            "stopping with %d records",
                            page, len(records),
                        )
                        break
                    raise
                page_records = self.parse_list(resp.text)
                if total is None:
                    total = self.parse_total_count(resp.text)
                if not page_records:
                    break
                records.extend(page_records)
                if total is not None and len(records) >= total:
                    break
        finally:
            if owns_client:
                await client.aclose()
        logger.info("culture_portal: fetched %d records", len(records))
        return records
