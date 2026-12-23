from __future__ import annotations

from state_license_radar.lanes import CALL_LANE, EMAIL_LANE, FREE_LANE, classify_lane, split_lanes
from state_license_radar.models import EnrichedPractice, LicenseRecord


def _practice(email: str = "", website: str = "", phone: str = "") -> EnrichedPractice:
    record = LicenseRecord(
        state="FL",
        source="Florida DBPR",
        license_number="CE1",
        license_type="CE",
        practice_name="Test Spa",
        city="Miami",
        zip_code="33131",
    )
    return EnrichedPractice(record=record, email=email, website=website, phone=phone)


def test_custom_domain_goes_to_email_lane() -> None:
    lane, flags = classify_lane(_practice(email="elena@lumenaesthetics.example", website="https://lumenaesthetics.example"))
    assert lane == EMAIL_LANE
    assert flags == "custom_domain"


def test_gmail_yahoo_and_info_are_preserved_in_free_lane() -> None:
    gmail_lane, gmail_flags = classify_lane(_practice(email="ada@gmail.com", website="https://coralglow.example"))
    yahoo_lane, yahoo_flags = classify_lane(_practice(email="priya@yahoo.com"))
    info_lane, info_flags = classify_lane(_practice(email="info@harborskinstudio.example", website="https://harborskinstudio.example"))
    assert gmail_lane == FREE_LANE and "free_mailbox" in gmail_flags
    assert yahoo_lane == FREE_LANE and "free_mailbox" in yahoo_flags
    assert info_lane == FREE_LANE and "info_address" in info_flags


def test_phone_without_website_goes_to_call_list() -> None:
    lane, flags = classify_lane(_practice(phone="904-555-0144"))
    assert lane == CALL_LANE
    assert flags == "phone_no_website"


def test_split_lanes_keeps_three_explicit_buckets() -> None:
    practices = [
        _practice(email="elena@lumenaesthetics.example", website="https://lumenaesthetics.example"),
        _practice(email="ada@gmail.com"),
        _practice(email="info@studio.example"),
        _practice(phone="904-555-0144"),
    ]
    buckets = split_lanes(practices)
    assert len(buckets[EMAIL_LANE]) == 1
    assert len(buckets[FREE_LANE]) == 2
    assert len(buckets[CALL_LANE]) == 1
