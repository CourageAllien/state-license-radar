"""Florida DBPR Board of Cosmetology licensee extract adapter."""

from __future__ import annotations

from state_license_radar.adapters.base import StateAdapter
from state_license_radar.csvutil import get_field
from state_license_radar.models import LicenseRecord
from state_license_radar.normalize import collapse_ws, iso_date, looks_like_establishment

# Official headerless layout from DBPR cosmetology licensee downloads.
HEADERLESS_MAP = {
    "col_0": "board number",
    "col_1": "occupation code",
    "col_2": "licensee name",
    "col_3": "doing business as name",
    "col_4": "class code",
    "col_5": "address line 1",
    "col_6": "address line 2",
    "col_7": "address line 3",
    "col_8": "city",
    "col_9": "state",
    "col_10": "zip",
    "col_11": "county code",
    "col_12": "license number",
    "col_13": "primary status",
    "col_14": "secondary status",
    "col_15": "original licensure date",
    "col_16": "effective date",
    "col_17": "expiration date",
}

SALON_OCCUPATIONS = {"CE", "C3"}
ACTIVE_STATUSES = {"c", "current", "a", "active", "p", "probation"}


class FloridaDBPRAdapter(StateAdapter):
    state_code = "FL"
    source_name = "Florida DBPR"
    sample_filename = "sample_fl_dbpr.csv"
    download_urls = (
        "https://www2.myfloridalicense.com/sto/file_download/extracts/COSMETOLOGYLICENSE_1.csv",
    )

    def parse_row(self, row: dict[str, str]) -> LicenseRecord | None:
        mapped = self._with_headerless_aliases(row)
        occupation = get_field(mapped, "occupation code", "occupation", "class code").upper()
        license_type = get_field(
            mapped, "license type", "occupation description", "occupation code", "class code"
        )
        dba = get_field(mapped, "doing business as name", "dba name", "dba", "business name")
        licensee = get_field(mapped, "licensee name", "name", "owner name")
        practice = dba or licensee
        if not practice:
            return None
        if occupation and occupation not in SALON_OCCUPATIONS:
            if not looks_like_establishment(license_type, occupation):
                return None
        elif not occupation and not looks_like_establishment(f"{license_type} {practice}"):
            # Keep DBA salon/spa names even when occupation is missing in a trimmed export.
            blob = practice.lower()
            if not any(token in blob for token in ("spa", "salon", "skin", "aesthetic", "laser", "clinic")):
                return None
        status = get_field(mapped, "primary status", "license status", "status")
        if status and status.strip().lower() not in ACTIVE_STATUSES and len(status.strip()) > 2:
            if "current" not in status.lower() and "active" not in status.lower():
                return None
        license_number = get_field(mapped, "license number", "lic #", "license")
        if not license_number:
            return None
        address_parts = [
            get_field(mapped, "address line 1", "address 1", "address"),
            get_field(mapped, "address line 2", "address 2"),
            get_field(mapped, "address line 3", "address 3"),
        ]
        return LicenseRecord(
            state="FL",
            source=self.source_name,
            license_number=license_number,
            license_type=license_type or occupation or "Cosmetology Salon",
            practice_name=collapse_ws(practice),
            owner_name=collapse_ws(licensee),
            address=collapse_ws(" ".join(part for part in address_parts if part)),
            city=collapse_ws(get_field(mapped, "city")),
            zip_code=get_field(mapped, "zip", "zip code"),
            county=get_field(mapped, "county code", "county"),
            phone=get_field(mapped, "phone", "phone number", "business phone"),
            email=get_field(mapped, "email", "email address"),
            website=get_field(mapped, "website", "url"),
            status=status,
            original_issue_date=iso_date(
                get_field(mapped, "original licensure date", "original license date", "issue date")
            ),
            effective_date=iso_date(
                get_field(mapped, "effective date", "status effective date")
            ),
            expiration_date=iso_date(get_field(mapped, "expiration date", "license expiration date")),
            raw=mapped,
        )

    def _with_headerless_aliases(self, row: dict[str, str]) -> dict[str, str]:
        if "col_0" not in row:
            return row
        mapped = dict(row)
        for src, dest in HEADERLESS_MAP.items():
            if src in row and dest not in mapped:
                mapped[dest] = row[src]
        return mapped
