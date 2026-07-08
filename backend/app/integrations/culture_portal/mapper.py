"""Culture Portal raw record → NormalizedEvent.

Field names are verified against the live B553457 `period2` response:
`seq`, `title`, `place`, `area`, `sigungu`, `startDate`, `endDate`, `thumbnail`,
`gpsX` (lng) / `gpsY` (lat), and `realmName` (분야: 전시/공연/...). The dataset mixes
exhibitions and performances, so `type` is derived from `realmName`. This endpoint
provides no ticketing link, description, or price, so those stay null.
"""

from app.domain.events.enums import EventType
from app.domain.events.schemas import NormalizedEvent, NormalizedVenue
from app.integrations.base import RawRecord

from .client import parse_portal_date

# realmName / serviceName values that indicate a performance rather than an exhibition.
_PERFORMANCE_REALMS = ("공연", "음악", "연극", "무용", "뮤지컬", "국악", "콘서트", "오페라")


def _first(record: RawRecord, *keys: str) -> str | None:
    for key in keys:
        value = record.get(key)
        if value is not None:
            value = str(value).strip()
            if value:
                return value
    return None


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _derive_type(realm: str | None) -> EventType:
    if realm and any(token in realm for token in _PERFORMANCE_REALMS):
        return EventType.performance
    return EventType.exhibition


def map_culture_portal_record(record: RawRecord) -> NormalizedEvent | None:
    source_id = _first(record, "seq")
    title = _first(record, "title")
    if not source_id or not title:
        return None

    realm = _first(record, "realmName", "serviceName")
    event_type = _derive_type(realm)

    venue_name = _first(record, "place")
    venue = None
    if venue_name:
        venue = NormalizedVenue(
            name=venue_name,
            region=_first(record, "area"),
            lat=_to_float(_first(record, "gpsY")),
            lng=_to_float(_first(record, "gpsX")),
            category="gallery" if event_type == EventType.exhibition else "theater",
        )

    image = _first(record, "thumbnail")
    return NormalizedEvent(
        source="culture_portal",
        source_id=source_id,
        type=event_type,
        title=title,
        start_date=parse_portal_date(_first(record, "startDate")),
        end_date=parse_portal_date(_first(record, "endDate")),
        images=[image] if image else [],
        venue=venue,
    )
