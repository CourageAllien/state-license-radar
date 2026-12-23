"""Shared dataclasses for license records, contacts, and pipeline outputs."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LicenseRecord:
    """Normalized establishment license from any state adapter."""

    state: str
    source: str
    license_number: str
    license_type: str
    practice_name: str
    owner_name: str = ""
    address: str = ""
    city: str = ""
    zip_code: str = ""
    county: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    status: str = ""
    original_issue_date: str = ""
    effective_date: str = ""
    expiration_date: str = ""
    event_type: str = "issued"  # issued | transferred
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def cache_key(self) -> str:
        return f"{self.state}:{self.license_number}".upper()

    def to_row(self) -> dict[str, str]:
        return {
            "state": self.state,
            "source": self.source,
            "license_number": self.license_number,
            "license_type": self.license_type,
            "practice_name": self.practice_name,
            "owner_name": self.owner_name,
            "address": self.address,
            "city": self.city,
            "zip_code": self.zip_code,
            "county": self.county,
            "phone": self.phone,
            "email": self.email,
            "website": self.website,
            "status": self.status,
            "original_issue_date": self.original_issue_date,
            "effective_date": self.effective_date,
            "expiration_date": self.expiration_date,
            "event_type": self.event_type,
        }


@dataclass
class MapsListing:
    name: str
    city: str = ""
    zip_code: str = ""
    state: str = ""
    phone: str = ""
    website: str = ""
    address: str = ""


@dataclass
class EnrichedPractice:
    record: LicenseRecord
    website: str = ""
    domain: str = ""
    phone: str = ""
    email: str = ""
    enrichment_source: str = "license"
    maps_match: bool = False
    lane: str = ""
    lane_flags: str = ""

    def to_row(self) -> dict[str, str]:
        row = self.record.to_row()
        row.update(
            {
                "website": self.website or self.record.website,
                "domain": self.domain,
                "phone": self.phone or self.record.phone,
                "email": self.email or self.record.email,
                "enrichment_source": self.enrichment_source,
                "maps_match": "yes" if self.maps_match else "no",
                "lane": self.lane,
                "lane_flags": self.lane_flags,
            }
        )
        return row


def dataclass_to_dict(obj: Any) -> dict[str, Any]:
    return asdict(obj)
