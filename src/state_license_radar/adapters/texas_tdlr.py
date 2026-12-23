"""Texas TDLR cosmetology establishment adapter."""

from __future__ import annotations

from state_license_radar.adapters.base import StateAdapter
from state_license_radar.csvutil import get_field
from state_license_radar.models import LicenseRecord
from state_license_radar.normalize import collapse_ws, iso_date, parse_city_state_zip

ESTABLISHMENT_TYPES = (
    "cosmo salon",
    "cosmetology establishment",
    "mini establishment",
    "mini-establishment",
    "beauty salon",
    "facial salon",
    "full service salon",
)
ESTABLISHMENT_SUBTYPES = {"CS", "FS", "MS", "FM", "HS", "WS"}


class TexasTDLRAdapter(StateAdapter):
    state_code = "TX"
    source_name = "Texas TDLR"
    sample_filename = "sample_tx_tdlr.csv"
    download_urls = (
        "https://data.texas.gov/api/v3/views/7358-krk7/export.csv?accessType=DOWNLOAD",
    )

    def parse_row(self, row: dict[str, str]) -> LicenseRecord | None:
        license_type = get_field(row, "license type", "lic type")
        subtype = get_field(row, "license subtype", "subtype").upper()
        type_blob = license_type.lower()
        is_establishment = any(token in type_blob for token in ESTABLISHMENT_TYPES)
        if subtype in ESTABLISHMENT_SUBTYPES:
            is_establishment = True
        if not is_establishment:
            return None
        practice = get_field(row, "business name", "doing business as name", "dba") or get_field(
            row, "name", "owner name"
        )
        license_number = get_field(row, "license number", "license")
        if not practice or not license_number:
            return None
        city_state_zip = get_field(row, "business city, state zip", "business city state zip")
        city, _state, zip_code = parse_city_state_zip(city_state_zip)
        city = city or get_field(row, "city", "business city")
        zip_code = zip_code or get_field(row, "business zip", "zip", "zip code")
        address = collapse_ws(
            " ".join(
                part
                for part in (
                    get_field(row, "business address-line1", "business address line1", "address"),
                    get_field(row, "business address-line2", "business address line2"),
                )
                if part
            )
        )
        phone = get_field(
            row, "business telephone", "business phone", "phone number", "owner telephone", "phone"
        )
        return LicenseRecord(
            state="TX",
            source=self.source_name,
            license_number=license_number,
            license_type=license_type or subtype or "Cosmetology Establishment",
            practice_name=collapse_ws(practice),
            owner_name=collapse_ws(get_field(row, "owner name", "name")),
            address=address,
            city=collapse_ws(city),
            zip_code=zip_code,
            county=get_field(row, "business county", "county"),
            phone=phone,
            email=get_field(row, "email", "email address"),
            website=get_field(row, "website"),
            status=get_field(row, "status", "license status") or "Current",
            original_issue_date=iso_date(
                get_field(row, "license issue date", "original issue date", "issue date")
            ),
            effective_date=iso_date(
                get_field(row, "effective date", "status effective date", "transfer date")
            ),
            expiration_date=iso_date(
                get_field(
                    row,
                    "license expiration date (mmddccyy)",
                    "license expiration date",
                    "expiration date",
                )
            ),
            raw=row,
        )
