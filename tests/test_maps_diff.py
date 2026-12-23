from __future__ import annotations

from pathlib import Path

from state_license_radar.maps_diff import isolate_unlisted, listing_matches, load_maps_baseline
from state_license_radar.models import LicenseRecord, MapsListing


def test_normalized_name_and_city_or_zip_match() -> None:
    record = LicenseRecord(
        state="FL",
        source="Florida DBPR",
        license_number="CE1",
        license_type="CE",
        practice_name="Biscayne Glow Salon, LLC",
        city="Miami",
        zip_code="33131-4001",
    )
    listing = MapsListing(name="Biscayne Glow Salon", city="Miami", zip_code="33131")
    assert listing_matches(record, listing)


def test_same_name_different_city_does_not_match() -> None:
    record = LicenseRecord(
        state="FL",
        source="Florida DBPR",
        license_number="CE1",
        license_type="CE",
        practice_name="Glow Studio",
        city="Tampa",
        zip_code="33602",
    )
    listing = MapsListing(name="Glow Studio", city="Miami", zip_code="33131")
    assert not listing_matches(record, listing)


def test_isolate_unlisted_drops_maps_hits(data_dir: Path) -> None:
    listings = load_maps_baseline(data_dir / "sample_baseline_maps.csv")
    records = [
        LicenseRecord(
            state="FL",
            source="Florida DBPR",
            license_number="CE0987601",
            license_type="CE",
            practice_name="Biscayne Glow Salon",
            city="Miami",
            zip_code="33131",
        ),
        LicenseRecord(
            state="FL",
            source="Florida DBPR",
            license_number="CE1234501",
            license_type="CE",
            practice_name="Lumen Aesthetics",
            city="Miami",
            zip_code="33131",
        ),
    ]
    unlisted, matched = isolate_unlisted(records, listings)
    assert [item.practice_name for item in matched] == ["Biscayne Glow Salon"]
    assert [item.practice_name for item in unlisted] == ["Lumen Aesthetics"]
