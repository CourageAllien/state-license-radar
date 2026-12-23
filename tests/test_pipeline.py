from __future__ import annotations

from datetime import date
from pathlib import Path

from state_license_radar.csvutil import read_csv_rows
from state_license_radar.linter import lint_drafts
from state_license_radar.pipeline import run_pipeline


AS_OF = date(2026, 12, 23)


def test_sample_pipeline_writes_three_lanes_and_clean_drafts(tmp_path: Path, data_dir: Path) -> None:
    output_dir = tmp_path / "outputs"
    result = run_pipeline(
        state="ALL",
        sample=True,
        baseline_maps_csv=str(data_dir / "sample_baseline_maps.csv"),
        enrichment_csv=str(data_dir / "sample_enrichment.csv"),
        since_days=120,
        data_dir=str(data_dir),
        output_dir=str(output_dir),
        cache_path=str(tmp_path / "seen.db"),
        reset_cache=True,
        as_of=AS_OF,
    )
    assert result.email_lane >= 3
    assert result.free_lane >= 3
    assert result.call_lane >= 3
    assert result.maps_matched >= 3
    assert result.drafts == result.email_lane + result.free_lane
    assert result.lint_failures == 0

    email_rows = read_csv_rows(output_dir / "new_practices_email_lane.csv")
    free_rows = read_csv_rows(output_dir / "free_and_info_lane.csv")
    call_rows = read_csv_rows(output_dir / "no_website_call_list.csv")
    drafts = read_csv_rows(output_dir / "email_drafts.csv")

    assert email_rows
    assert any("gmail.com" in row["email"] or "yahoo.com" in row["email"] for row in free_rows)
    assert any(row["email"].startswith("info@") for row in free_rows)
    assert all(row["phone"] and not row["website"] for row in call_rows)
    assert drafts
    assert lint_drafts(drafts) == []
    assert all("{{state}}" in row["subject"] or "{{state}}" in row["body"] for row in drafts)

    # Maps-listed practices should not appear in outbound lanes.
    lane_names = {row["practice_name"] for row in email_rows + free_rows + call_rows}
    assert "Biscayne Glow Salon" not in lane_names
    assert "South Congress Salon" not in lane_names
    assert "Venice Boardwalk Salon" not in lane_names


def test_second_run_dedups_seen_licenses(tmp_path: Path, data_dir: Path) -> None:
    kwargs = dict(
        state="FL",
        sample=True,
        baseline_maps_csv=str(data_dir / "sample_baseline_maps.csv"),
        enrichment_csv=str(data_dir / "sample_enrichment.csv"),
        since_days=120,
        data_dir=str(data_dir),
        output_dir=str(tmp_path / "outputs"),
        cache_path=str(tmp_path / "seen.db"),
        as_of=AS_OF,
    )
    first = run_pipeline(reset_cache=True, **kwargs)
    second = run_pipeline(**kwargs)
    assert first.unseen > 0
    assert second.unseen == 0
    assert second.email_lane == 0
