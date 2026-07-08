"""Tests for Culture Portal XML parsing and mapping.

Sample XML mirrors the live B553457 `period2` envelope (verified against the real API).
"""

from datetime import date

from app.domain.events.enums import EventType
from app.integrations.culture_portal.client import CulturePortalClient, parse_portal_date
from app.integrations.culture_portal.mapper import map_culture_portal_record

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<response>
  <header><resultCode>00</resultCode><resultMsg>정상입니다.</resultMsg></header>
  <body>
    <totalCount>2</totalCount>
    <items>
      <item>
        <serviceName>전시</serviceName>
        <seq>319005</seq>
        <title>패트릭 블랑: 수직정원</title>
        <startDate>20260701</startDate>
        <endDate>20260930</endDate>
        <place>부산현대미술관</place>
        <realmName>전시</realmName>
        <area>부산</area>
        <sigungu>사하구</sigungu>
        <thumbnail>http://example.com/art.jpg</thumbnail>
        <gpsX>128.9427</gpsX>
        <gpsY>35.1092</gpsY>
      </item>
      <item>
        <serviceName>공연</serviceName>
        <seq>500001</seq>
        <title>여름 국악 콘서트</title>
        <startDate>20260801</startDate>
        <endDate>20260801</endDate>
        <place>국립국악원</place>
        <realmName>공연</realmName>
        <area>서울</area>
      </item>
    </items>
  </body>
</response>
"""


def test_parse_portal_date_formats():
    assert parse_portal_date("20260701") == date(2026, 7, 1)
    assert parse_portal_date("2026-07-01") == date(2026, 7, 1)
    assert parse_portal_date(None) is None
    assert parse_portal_date("bad") is None


def test_parse_list_extracts_items():
    records = CulturePortalClient.parse_list(SAMPLE_XML)
    assert len(records) == 2
    assert records[0]["seq"] == "319005"
    assert records[0]["gpsX"] == "128.9427"


def test_parse_list_empty_envelope():
    empty = "<response><body><items></items></body></response>"
    assert CulturePortalClient.parse_list(empty) == []


def test_parse_total_count():
    assert CulturePortalClient.parse_total_count(SAMPLE_XML) == 2
    assert CulturePortalClient.parse_total_count("<response><body/></response>") is None


def test_map_exhibition_with_coordinates():
    record = CulturePortalClient.parse_list(SAMPLE_XML)[0]
    event = map_culture_portal_record(record)
    assert event is not None
    assert event.source == "culture_portal"
    assert event.source_id == "319005"
    assert event.type == EventType.exhibition
    assert event.title == "패트릭 블랑: 수직정원"
    assert event.start_date == date(2026, 7, 1)
    assert event.end_date == date(2026, 9, 30)
    assert event.images == ["http://example.com/art.jpg"]
    assert event.venue is not None
    assert event.venue.name == "부산현대미술관"
    assert event.venue.region == "부산"
    assert event.venue.lat == 35.1092
    assert event.venue.lng == 128.9427


def test_map_performance_realm_derives_type():
    record = CulturePortalClient.parse_list(SAMPLE_XML)[1]
    event = map_culture_portal_record(record)
    assert event is not None
    assert event.type == EventType.performance
    # no coordinates on this record → venue coords stay unset
    assert event.venue is not None
    assert event.venue.lat is None


def test_map_missing_identity_is_skipped():
    assert map_culture_portal_record({"title": "무제"}) is None
    assert map_culture_portal_record({"seq": "1"}) is None
