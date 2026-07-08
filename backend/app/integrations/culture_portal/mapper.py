"""Culture Portal raw record → NormalizedEvent.

Culture Portal supplies exhibition/cultural-event data, so records map to
`type=exhibition`. Field keys vary by dataset; several plausible aliases are tried and
must be reconciled with the approved dataset's real schema at implementation time
(docs/EXTERNAL_INTEGRATIONS.md). When no booking link is provided, `source_url` (the
original detail page) stands in for attribution.
"""

from app.domain.events.enums import EventType
from app.domain.events.schemas import NormalizedEvent, NormalizedVenue
from app.integrations.base import RawRecord
from app.integrations.culture_portal.client import parse_portal_date


def _first(record: RawRecord, *keys: str) -> str | None:
    for key in keys:
        value = record.get(key)
        if value is not None:
            value = str(value).strip()
            if value:
                return value
    return None


def map_culture_portal_record(record: RawRecord) -> NormalizedEvent | None:
    source_id = _first(record, "seq", "id", "contentId", "localId")
    title = _first(record, "title", "TITLE", "eventNm")
    if not source_id or not title:
        return None

    venue_name = _first(record, "place", "PLACE", "venue", "eventSite")
    venue = (
        NormalizedVenue(
            name=venue_name,
            address=_first(record, "placeAddr", "addr", "address"),
            region=_first(record, "area", "AREA", "region", "sido"),
            category="gallery",
        )
        if venue_name
        else None
    )

    image = _first(record, "imgUrl", "IMAGE_OBJECT", "thumbnail", "imageUrl")
    return NormalizedEvent(
        source="culture_portal",
        source_id=source_id,
        type=EventType.exhibition,
        title=title,
        description=_first(record, "contents", "CONTENTS", "description"),
        start_date=parse_portal_date(_first(record, "startDate", "STA_DATE", "eventStartDate")),
        end_date=parse_portal_date(_first(record, "endDate", "END_DATE", "eventEndDate")),
        price_info=_first(record, "charge", "CHARGE", "price"),
        images=[image] if image else [],
        source_url=_first(record, "url", "URL", "homepage", "linkUrl"),
        venue=venue,
    )
