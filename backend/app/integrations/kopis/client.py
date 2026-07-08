"""KOPIS (Korea Performing Arts Box Office Information System) client.

Fetches the performance list from the KOPIS Open API (XML). Field names and the
detail endpoint should be re-verified against current KOPIS docs before production
(docs/EXTERNAL_INTEGRATIONS.md) — this covers the list endpoint, which is enough to
build a normalized event; enrichment via the per-performance detail endpoint is a
follow-up.

XML parsing is a pure staticmethod (`parse_list`) so it can be unit-tested without any
network access.
"""

import logging
from datetime import date, datetime, timedelta
from xml.etree import ElementTree as ET

import httpx

from app.integrations.base import RawRecord
from app.integrations.http import get_with_retry

logger = logging.getLogger(__name__)

_KOPIS_DATE_FORMATS = ("%Y.%m.%d", "%Y-%m-%d", "%Y%m%d")


def parse_kopis_date(value: str | None) -> date | None:
    if not value:
        return None
    value = value.strip()
    for fmt in _KOPIS_DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


class KopisClient:
    source_name = "kopis"
    BASE_URL = "http://www.kopis.or.kr/openApi/restful"

    def __init__(
        self,
        api_key: str,
        *,
        rows: int = 100,
        lookback_days: int = 0,
        lookahead_days: int = 180,
        max_pages: int = 50,
        client: httpx.AsyncClient | None = None,
    ):
        self.api_key = api_key
        self.rows = rows
        self.lookback_days = lookback_days
        self.lookahead_days = lookahead_days
        self.max_pages = max_pages
        self._client = client

    @staticmethod
    def parse_list(xml_text: str) -> list[RawRecord]:
        """Parse a KOPIS list response into a list of flat dicts (one per <db>)."""
        root = ET.fromstring(xml_text)
        records: list[RawRecord] = []
        for db in root.findall("db"):
            record: RawRecord = {child.tag: (child.text or "").strip() for child in db}
            records.append(record)
        return records

    async def fetch(self) -> list[RawRecord]:
        today = date.today()
        stdate = (today - timedelta(days=self.lookback_days)).strftime("%Y%m%d")
        eddate = (today + timedelta(days=self.lookahead_days)).strftime("%Y%m%d")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(timeout=30.0)
        records: list[RawRecord] = []
        try:
            for page in range(1, self.max_pages + 1):
                params = {
                    "service": self.api_key,
                    "stdate": stdate,
                    "eddate": eddate,
                    "cpage": page,
                    "rows": self.rows,
                }
                try:
                    resp = await get_with_retry(client, f"{self.BASE_URL}/pblprfr", params)
                except Exception:
                    # A later page failing (KOPIS 400s intermittently past the end /
                    # under load) shouldn't discard the pages already collected; only
                    # a first-page failure (e.g. bad key) is fatal.
                    if records:
                        logger.warning(
                            "kopis: page %d failed after retries; stopping with %d records",
                            page, len(records),
                        )
                        break
                    raise
                page_records = self.parse_list(resp.text)
                records.extend(page_records)
                if len(page_records) < self.rows:
                    break
        finally:
            if owns_client:
                await client.aclose()
        logger.info("kopis: fetched %d records", len(records))
        return records
