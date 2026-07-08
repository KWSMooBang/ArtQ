"""Tests for Culture Portal JSON parsing and mapping."""

from datetime import date

from app.domain.events.enums import EventType
from app.integrations.culture_portal.client import CulturePortalClient, parse_portal_date
from app.integrations.culture_portal.mapper import map_culture_portal_record

ENVELOPE = {
    "response": {
        "body": {
            "items": {
                "item": [
                    {
                        "seq": "12345",
                        "title": "현대미술 특별전",
                        "place": "국립현대미술관",
                        "area": "서울",
                        "startDate": "20260701",
                        "endDate": "20260930",
                        "imgUrl": "http://example.com/art.jpg",
                        "charge": "무료",
                        "url": "http://example.com/detail/12345",
                    }
                ]
            }
        }
    }
}


def test_parse_portal_date_formats():
    assert parse_portal_date("20260701") == date(2026, 7, 1)
    assert parse_portal_date("2026-07-01") == date(2026, 7, 1)
    assert parse_portal_date(None) is None
    assert parse_portal_date("bad") is None


def test_parse_list_envelope():
    records = CulturePortalClient.parse_list(ENVELOPE)
    assert len(records) == 1
    assert records[0]["seq"] == "12345"


def test_parse_list_plain_list_fallback():
    records = CulturePortalClient.parse_list([{"seq": "1"}, {"seq": "2"}, "junk"])
    assert len(records) == 2


def test_parse_list_single_item_unwrapped():
    payload = {"response": {"body": {"items": {"item": {"seq": "9"}}}}}
    assert CulturePortalClient.parse_list(payload) == [{"seq": "9"}]


def test_map_culture_portal_record():
    record = CulturePortalClient.parse_list(ENVELOPE)[0]
    event = map_culture_portal_record(record)
    assert event is not None
    assert event.source == "culture_portal"
    assert event.source_id == "12345"
    assert event.type == EventType.exhibition
    assert event.title == "현대미술 특별전"
    assert event.start_date == date(2026, 7, 1)
    assert event.end_date == date(2026, 9, 30)
    assert event.price_info == "무료"
    assert event.images == ["http://example.com/art.jpg"]
    assert event.source_url == "http://example.com/detail/12345"
    assert event.venue is not None
    assert event.venue.name == "국립현대미술관"


def test_map_culture_portal_missing_identity_is_skipped():
    assert map_culture_portal_record({"title": "무제"}) is None
