"""Diff newly licensed practices against a Google Maps or Overture baseline CSV."""

from __future__ import annotations

from pathlib import Path

from state_license_radar.csvutil import get_field, read_csv_rows
from state_license_radar.models import LicenseRecord, MapsListing
from state_license_radar.normalize import normalize_city, normalize_name, normalize_zip


def load_maps_baseline(path: str | Path | None) -> list[MapsListing]:
    if not path:
        return []
    listings: list[MapsListing] = []
    for row in read_csv_rows(path):
        name = get_field(row, "name", "practice_name", "business_name", "title")
        if not name:
            continue
        listings.append(
            MapsListing(
                name=name,
                city=get_field(row, "city", "locality"),
                zip_code=get_field(row, "zip", "zip_code", "postal_code", "postcode"),
                state=get_field(row, "state", "region"),
                phone=get_field(row, "phone", "telephone"),
                website=get_field(row, "website", "url", "site"),
                address=get_field(row, "address", "street"),
            )
        )
    return listings


def listing_matches(record: LicenseRecord, listing: MapsListing) -> bool:
    if normalize_name(record.practice_name) != normalize_name(listing.name):
        return False
    record_zip = normalize_zip(record.zip_code)
    listing_zip = normalize_zip(listing.zip_code)
    if record_zip and listing_zip and record_zip == listing_zip:
        return True
    record_city = normalize_city(record.city)
    listing_city = normalize_city(listing.city)
    if record_city and listing_city and record_city == listing_city:
        return True
    return False


def find_maps_match(record: LicenseRecord, listings: list[MapsListing]) -> MapsListing | None:
    for listing in listings:
        if listing_matches(record, listing):
            return listing
    return None


def isolate_unlisted(
    records: list[LicenseRecord],
    listings: list[MapsListing],
) -> tuple[list[LicenseRecord], list[LicenseRecord]]:
    """Return (unlisted, already_on_maps)."""
    if not listings:
        return records, []
    unlisted: list[LicenseRecord] = []
    matched: list[LicenseRecord] = []
    for record in records:
        if find_maps_match(record, listings):
            matched.append(record)
        else:
            unlisted.append(record)
    return unlisted, matched
