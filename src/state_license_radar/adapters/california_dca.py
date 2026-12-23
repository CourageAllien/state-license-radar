"""California DCA Board of Barbering and Cosmetology adapter."""

from __future__ import annotations

from state_license_radar.adapters.base import StateAdapter
from state_license_radar.csvutil import get_field
from state_license_radar.models import LicenseRecord
from state_license_radar.normalize import collapse_ws, iso_date

ESTABLISHMENT_TYPES = (
    "establishment",
    "salon",
    "spa",
    "clinic",
)


class CaliforniaDCAAdapter(StateAdapter):
    state_code = "CA"
    source_name = "California DCA"
    sample_filename = "sample_ca_dca.csv"
    download_urls = ()

    def parse_row(self, row: dict[str, str]) -> LicenseRecord | None:
        license_type = get_field(row, "license type", "license type name", "license type code")
        indiv_org = get_field(row, "indiv/org", "individual or organization indicator", "indiv org")
        org_name = get_field(row, "org/last name", "organization/last name", "org last name")
        first_name = get_field(row, "first name")
        last_name = org_name if indiv_org.upper().startswith("I") else ""
        is_org = indiv_org.upper().startswith("O") or (
            not indiv_org and any(token in license_type.lower() for token in ESTABLISHMENT_TYPES)
        )
        if not is_org:
            return None
        if license_type and not any(token in license_type.lower() for token in ESTABLISHMENT_TYPES):
            # Organization rows that are schools are out of scope.
            if "school" in license_type.lower():
                return None
        practice = org_name or get_field(row, "business name", "dba")
        license_number = get_field(row, "license number", "license")
        if not practice or not license_number:
            return None
        status = get_field(row, "license status", "status")
        if status and status.lower() not in {"current", "active", "clear", "renewed"}:
            if "current" not in status.lower() and "active" not in status.lower():
                return None
        owner = collapse_ws(" ".join(part for part in (first_name, last_name) if part))
        address = collapse_ws(
            " ".join(
                part
                for part in (
                    get_field(row, "address line 1", "address 1", "address"),
                    get_field(row, "address line 2", "address 2"),
                )
                if part
            )
        )
        return LicenseRecord(
            state="CA",
            source=self.source_name,
            license_number=license_number,
            license_type=license_type or "Establishment",
            practice_name=collapse_ws(practice),
            owner_name=owner or collapse_ws(get_field(row, "owner name")),
            address=address,
            city=collapse_ws(get_field(row, "city")),
            zip_code=get_field(row, "zip", "zip code"),
            county=get_field(row, "county"),
            phone=get_field(row, "phone", "telephone"),
            email=get_field(row, "email"),
            website=get_field(row, "website"),
            status=status,
            original_issue_date=iso_date(
                get_field(row, "original issue date", "original licensure date", "issue date")
            ),
            effective_date=iso_date(get_field(row, "effective date", "status date")),
            expiration_date=iso_date(get_field(row, "expiration date")),
            raw=row,
        )
