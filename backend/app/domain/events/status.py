"""Status derivation.

`Event.status` is derived by comparing the event's start/end dates against "today".
Per docs/ARCHITECTURE.md, "today" is anchored to KST (Asia/Seoul) since it's a
user-facing concept, regardless of server timezone. The sync job re-derives status on
every run (docs/EXTERNAL_INTEGRATIONS.md — "status refresh" stage).
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.domain.events.enums import EventStatus

# An event whose end date is within this many days of today is "ending soon".
ENDING_SOON_DAYS = 7

_KST = ZoneInfo("Asia/Seoul")


def today_kst() -> date:
    """Current calendar date in KST."""
    return datetime.now(_KST).date()


def derive_status(
    start_date: date | None,
    end_date: date | None,
    today: date | None = None,
) -> EventStatus:
    """Classify an event by its run dates relative to `today` (KST if not given).

    Missing dates are treated leniently: an event with no known end date is never
    considered ended/ending-soon, and one with no start date is never upcoming.
    """
    today = today or today_kst()

    if end_date is not None and end_date < today:
        return EventStatus.ended
    if start_date is not None and start_date > today:
        return EventStatus.upcoming
    if end_date is not None and (end_date - today) <= timedelta(days=ENDING_SOON_DAYS):
        return EventStatus.ending_soon
    return EventStatus.ongoing
