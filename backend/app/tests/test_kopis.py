"""Tests for KOPIS XML parsing and mapping."""

from datetime import date

from app.domain.events.enums import EventType
from app.integrations.kopis.client import KopisClient, parse_kopis_date
from app.integrations.kopis.mapper import map_kopis_record

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<dbs>
  <db>
    <mt20id>PF223344</mt20id>
    <prfnm>여름 재즈 콘서트</prfnm>
    <prfpdfrom>2026.07.01</prfpdfrom>
    <prfpdto>2026.07.20</prfpdto>
    <fcltynm>예술의전당</fcltynm>
    <poster>http://example.com/poster.jpg</poster>
    <area>서울특별시</area>
    <genrenm>대중음악</genrenm>
    <prfstate>공연중</prfstate>
  </db>
  <db>
    <mt20id>PF556677</mt20id>
    <prfnm>가을 연극</prfnm>
    <prfpdfrom>2026.09.01</prfpdfrom>
    <prfpdto>2026.09.30</prfpdto>
    <fcltynm>대학로극장</fcltynm>
    <poster></poster>
    <area>서울특별시</area>
  </db>
</dbs>
"""


def test_parse_kopis_date_formats():
    assert parse_kopis_date("2026.07.01") == date(2026, 7, 1)
    assert parse_kopis_date("2026-07-01") == date(2026, 7, 1)
    assert parse_kopis_date("20260701") == date(2026, 7, 1)
    assert parse_kopis_date("") is None
    assert parse_kopis_date(None) is None
    assert parse_kopis_date("not-a-date") is None


def test_parse_list_extracts_records():
    records = KopisClient.parse_list(SAMPLE_XML)
    assert len(records) == 2
    assert records[0]["mt20id"] == "PF223344"
    assert records[0]["prfnm"] == "여름 재즈 콘서트"


def test_map_kopis_record_full():
    record = KopisClient.parse_list(SAMPLE_XML)[0]
    event = map_kopis_record(record)
    assert event is not None
    assert event.source == "kopis"
    assert event.source_id == "PF223344"
    assert event.type == EventType.performance
    assert event.title == "여름 재즈 콘서트"
    assert event.start_date == date(2026, 7, 1)
    assert event.end_date == date(2026, 7, 20)
    assert event.images == ["http://example.com/poster.jpg"]
    assert "PF223344" in event.source_url
    assert event.venue is not None
    assert event.venue.name == "예술의전당"
    assert event.venue.region == "서울특별시"


def test_map_kopis_record_without_poster_has_no_images():
    record = KopisClient.parse_list(SAMPLE_XML)[1]
    event = map_kopis_record(record)
    assert event is not None
    assert event.images == []


def test_map_kopis_record_missing_identity_is_skipped():
    assert map_kopis_record({"prfnm": "무제"}) is None
    assert map_kopis_record({"mt20id": "PF1"}) is None
