"""Common contracts for external data-source integrations.

A source integration is a pair of:
  - a *client* that fetches raw records (`SourceClient.fetch`), and
  - a *mapper* that converts one raw record into a `NormalizedEvent` (or None to skip).

`service`/`jobs` code depends only on these contracts, never on a source's wire format
(docs/ARCHITECTURE.md — "External API integrations are isolated under integrations/").
"""

from typing import Protocol, runtime_checkable

from app.domain.events.schemas import NormalizedEvent

# A single raw record from a source, already parsed out of XML/JSON into a flat dict.
RawRecord = dict[str, object]


@runtime_checkable
class SourceClient(Protocol):
    """Fetches raw records from one external source."""

    source_name: str

    async def fetch(self) -> list[RawRecord]:
        ...


class Mapper(Protocol):
    """Maps one raw record to a normalized event, or returns None to skip it."""

    def __call__(self, record: RawRecord) -> NormalizedEvent | None:
        ...
