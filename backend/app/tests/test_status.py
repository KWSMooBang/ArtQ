"""Tests for status derivation."""

from datetime import date

from app.domain.events.enums import EventStatus
from app.domain.events.status import derive_status

TODAY = date(2026, 7, 8)


def test_ended_when_end_in_past():
    assert derive_status(date(2026, 1, 1), date(2026, 7, 7), TODAY) == EventStatus.ended


def test_upcoming_when_start_in_future():
    assert derive_status(date(2026, 8, 1), date(2026, 9, 1), TODAY) == EventStatus.upcoming


def test_ending_soon_within_window():
    # ends 5 days out → within the 7-day window
    assert derive_status(date(2026, 6, 1), date(2026, 7, 13), TODAY) == EventStatus.ending_soon


def test_ongoing_when_far_from_end():
    assert derive_status(date(2026, 6, 1), date(2026, 12, 1), TODAY) == EventStatus.ongoing


def test_ending_soon_boundary_is_inclusive():
    # exactly 7 days out is still "ending soon"
    assert derive_status(date(2026, 6, 1), date(2026, 7, 15), TODAY) == EventStatus.ending_soon
    # 8 days out is ongoing
    assert derive_status(date(2026, 6, 1), date(2026, 7, 16), TODAY) == EventStatus.ongoing


def test_missing_dates_default_to_ongoing():
    assert derive_status(None, None, TODAY) == EventStatus.ongoing
    # no end date → never ended/ending-soon
    assert derive_status(date(2020, 1, 1), None, TODAY) == EventStatus.ongoing
    # no start date → never upcoming
    assert derive_status(None, date(2026, 12, 1), TODAY) == EventStatus.ongoing
