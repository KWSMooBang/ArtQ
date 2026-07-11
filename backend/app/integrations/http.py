"""Shared HTTP helpers for source clients.

`get_with_retry` retries transient failures (network errors, 5xx, and the
intermittent 4xx some Korean open APIs return under load) a few times with linear
backoff before giving up. Paginated fetchers use it so a single flaky page doesn't
discard an entire successful sync.
"""

import asyncio
import logging

import httpx

logger = logging.getLogger(__name__)


async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    params: dict,
    *,
    retries: int = 2,
    backoff: float = 1.0,
) -> httpx.Response:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp
        except (httpx.HTTPStatusError, httpx.TransportError) as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(backoff * (attempt + 1))
    assert last_exc is not None
    raise last_exc
