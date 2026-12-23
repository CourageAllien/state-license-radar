from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from state_license_radar.cli import main
from state_license_radar.copygen import build_draft
from state_license_radar.models import EnrichedPractice, LicenseRecord
from state_license_radar.pipeline import run_pipeline
from state_license_radar.sequencer import (
    GENERIC_FIELDS,
    INSTANTLY_FIELDS,
    PLUSVIBE_FIELDS,
    SMARTLEAD_FIELDS,
    format_draft,
    resolve_sequencer,
)


AS_OF = date(2026, 12, 23)


def _sample_draft() -> dict[str, str]:
    practice = EnrichedPractice(
        record=LicenseRecord(
            state="FL",
            source="Florida DBPR",
            license_number="CE1",
            license_type="CE",
            practice_name="Lumen Aesthetics",
            owner_name="Elena Marlowe",
            city="Miami",
        ),
        email="elena@lumenaesthetics.example",
        website="https://lumenaesthetics.example",
        phone="(305) 555-1001",
        lane="new_practices_email_lane",
    )
    return build_draft(practice)


def _headers(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return next(csv.reader(handle))


def test_resolve_sequencer_defaults_and_rejects_unknown() -> None:
    assert resolve_sequencer(None) == "instantly"
    assert resolve_sequencer("Smartlead") == "smartlead"
    try:
        resolve_sequencer("mailchimp")
    except ValueError as exc:
        assert "Unsupported sequencer" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_instantly_headers_include_standard_and_custom_fields() -> None:
    row = format_draft(_sample_draft(), "instantly")
    assert list(row) == INSTANTLY_FIELDS
    assert row["email"] == "elena@lumenaesthetics.example"
    assert row["company_name"] == "Lumen Aesthetics"
    assert row["website"] == "https://lumenaesthetics.example"
    assert row["city"] == "Miami"
    assert row["state"] == "Florida"
    assert "{{state}}" in row["subject"]
    assert all(len(field) <= 20 for field in INSTANTLY_FIELDS)


def test_smartlead_headers_use_phone_number_and_location() -> None:
    row = format_draft(_sample_draft(), "smartlead")
    assert list(row) == SMARTLEAD_FIELDS
    assert row["phone_number"] == "(305) 555-1001"
    assert row["location"] == "Miami, Florida"
    assert "phone" not in row


def test_plusvibe_and_generic_keep_lint_status() -> None:
    plusvibe = format_draft(_sample_draft(), "plusvibe")
    generic = format_draft(_sample_draft(), "generic")
    assert list(plusvibe) == PLUSVIBE_FIELDS
    assert list(generic) == GENERIC_FIELDS
    assert plusvibe["lint_status"] == "pass"
    assert generic["lint_status"] == "pass"


def test_pipeline_default_export_is_instantly(tmp_path: Path, data_dir: Path) -> None:
    output_dir = tmp_path / "outputs"
    run_pipeline(
        state="ALL",
        sample=True,
        baseline_maps_csv=str(data_dir / "sample_baseline_maps.csv"),
        enrichment_csv=str(data_dir / "sample_enrichment.csv"),
        data_dir=str(data_dir),
        output_dir=str(output_dir),
        cache_path=str(tmp_path / "seen.db"),
        reset_cache=True,
        as_of=AS_OF,
    )
    assert _headers(output_dir / "email_drafts.csv") == INSTANTLY_FIELDS


def test_pipeline_sequencer_all_writes_each_format(tmp_path: Path, data_dir: Path) -> None:
    output_dir = tmp_path / "outputs"
    result = run_pipeline(
        state="FL",
        sample=True,
        baseline_maps_csv=str(data_dir / "sample_baseline_maps.csv"),
        enrichment_csv=str(data_dir / "sample_enrichment.csv"),
        data_dir=str(data_dir),
        output_dir=str(output_dir),
        cache_path=str(tmp_path / "seen.db"),
        reset_cache=True,
        as_of=AS_OF,
        sequencer="all",
    )
    assert _headers(output_dir / "email_drafts.csv") == INSTANTLY_FIELDS
    assert _headers(output_dir / "email_drafts_instantly.csv") == INSTANTLY_FIELDS
    assert _headers(output_dir / "email_drafts_smartlead.csv") == SMARTLEAD_FIELDS
    assert _headers(output_dir / "email_drafts_plusvibe.csv") == PLUSVIBE_FIELDS
    assert _headers(output_dir / "email_drafts_generic.csv") == GENERIC_FIELDS
    assert "drafts_smartlead" in result.outputs


def test_cli_sequencer_smartlead(tmp_path: Path, data_dir: Path) -> None:
    output_dir = tmp_path / "outputs"
    code = main(
        [
            "run",
            "--sample",
            "--state",
            "TX",
            "--baseline-maps-csv",
            str(data_dir / "sample_baseline_maps.csv"),
            "--enrichment-csv",
            str(data_dir / "sample_enrichment.csv"),
            "--data-dir",
            str(data_dir),
            "--output-dir",
            str(output_dir),
            "--cache-path",
            str(tmp_path / "seen.db"),
            "--reset-cache",
            "--as-of",
            "2026-12-23",
            "--sequencer",
            "smartlead",
        ]
    )
    assert code == 0
    assert _headers(output_dir / "email_drafts.csv") == SMARTLEAD_FIELDS
