"""KOPIS raw record → NormalizedEvent.

KOPIS is a performing-arts source, so every record maps to `type=performance`. The
list endpoint provides no ticketing link, so `booking_links` is left empty and the
KOPIS detail page is used as `source_url` for attribution (docs/EXTERNAL_INTEGRATIONS.md
— "Booking Link Handling").
"""

from app.domain.events.enums import EventType
from app.domain.events.schemas import NormalizedEvent, NormalizedVenue
from app.integrations.base import RawRecord
from app.integrations.kopis.client import parse_kopis_date

# KOPIS performance detail page (for source attribution).
_DETAIL_URL = "https://www.kopis.or.kr/por/db/pblprfr/pblprfrView.do?mt20Id={id}"


def _text(record: RawRecord, key: str) -> str | None:
    value = record.get(key)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def map_kopis_record(record: RawRecord) -> NormalizedEvent | None:
    source_id = _text(record, "mt20id")
    title = _text(record, "prfnm")
    if not source_id or not title:
        # Without an identity key and a title the record is unusable.
        return None

    venue_name = _text(record, "fcltynm")
    venue = (
        NormalizedVenue(
            name=venue_name,
            region=_text(record, "area"),
            category="theater",
        )
        if venue_name
        else None
    )

    poster = _text(record, "poster")
    return NormalizedEvent(
        source="kopis",
        source_id=source_id,
        type=EventType.performance,
        title=title,
        start_date=parse_kopis_date(_text(record, "prfpdfrom")),
        end_date=parse_kopis_date(_text(record, "prfpdto")),
        images=[poster] if poster else [],
        source_url=_DETAIL_URL.format(id=source_id),
        venue=venue,
    )
