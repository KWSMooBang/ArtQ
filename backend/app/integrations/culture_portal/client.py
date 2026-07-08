"""Culture Portal (data.go.kr) exhibition client.

Fetches cultural-event/exhibition data from a Public Data Portal (data.go.kr) Open API
in JSON. The concrete endpoint path and field names depend on which specific data.go.kr
dataset is approved for the project and MUST be re-verified at implementation time
(docs/EXTERNAL_INTEGRATIONS.md) — hence base URL / endpoint / param names are all
injectable. Response extraction assumes the standard data.go.kr envelope
`response.body.items.item[]`, with a fallback to a plain list.

JSON extraction is a pure staticmethod (`parse_list`) for network-free unit testing.
"""

import logging
from datetime import date, datetime

import httpx

from app.integrations.base import RawRecord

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
    # Placeholder — replace with the approved dataset's real base/endpoint.
    BASE_URL = "https://apis.data.go.kr/B553457/cultureinfo"
    ENDPOINT = "period2"

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str | None = None,
        endpoint: str | None = None,
        rows: int = 100,
        max_pages: int = 50,
        client: httpx.AsyncClient | None = None,
    ):
        self.api_key = api_key
        self.base_url = (base_url or self.BASE_URL).rstrip("/")
        self.endpoint = endpoint or self.ENDPOINT
        self.rows = rows
        self.max_pages = max_pages
        self._client = client

    @staticmethod
    def parse_list(payload: dict | list) -> list[RawRecord]:
        """Extract the item list from a data.go.kr JSON payload."""
        if isinstance(payload, list):
            return [r for r in payload if isinstance(r, dict)]
        items = (
            payload.get("response", {})
            .get("body", {})
            .get("items", {})
        )
        if isinstance(items, dict):
            item = items.get("item", [])
        else:
            item = items or []
        if isinstance(item, dict):  # single-item responses come back unwrapped
            item = [item]
        return [r for r in item if isinstance(r, dict)]

    async def fetch(self) -> list[RawRecord]:
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(timeout=30.0)
        records: list[RawRecord] = []
        try:
            for page in range(1, self.max_pages + 1):
                resp = await client.get(
                    f"{self.base_url}/{self.endpoint}",
                    params={
                        "serviceKey": self.api_key,
                        "pageNo": page,
                        "numOfRows": self.rows,
                        "_type": "json",
                    },
                )
                resp.raise_for_status()
                page_records = self.parse_list(resp.json())
                records.extend(page_records)
                if len(page_records) < self.rows:
                    break
        finally:
            if owns_client:
                await client.aclose()
        logger.info("culture_portal: fetched %d records", len(records))
        return records
