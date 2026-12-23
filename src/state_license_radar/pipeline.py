"""End-to-end radar pipeline: load, dedup, Maps diff, enrich, split, draft."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from state_license_radar.adapters import get_adapter, resolve_states
from state_license_radar.cache import SeenCache
from state_license_radar.copygen import generate_drafts
from state_license_radar.sequencer import export_targets, fields_for, format_drafts, resolve_sequencer
from state_license_radar.csvutil import write_csv
from state_license_radar.enrich import enrich_record, load_enrichment_csv
from state_license_radar.lanes import CALL_LANE, EMAIL_LANE, FREE_LANE, split_lanes
from state_license_radar.linter import lint_drafts
from state_license_radar.maps_diff import isolate_unlisted, load_maps_baseline
from state_license_radar.models import EnrichedPractice, LicenseRecord

LANE_FIELDS = [
    "state",
    "source",
    "license_number",
    "license_type",
    "practice_name",
    "owner_name",
    "address",
    "city",
    "zip_code",
    "phone",
    "email",
    "website",
    "domain",
    "event_type",
    "original_issue_date",
    "effective_date",
    "enrichment_source",
    "lane",
    "lane_flags",
]


@dataclass
class PipelineResult:
    loaded: int = 0
    unseen: int = 0
    unlisted: int = 0
    maps_matched: int = 0
    email_lane: int = 0
    free_lane: int = 0
    call_lane: int = 0
    drafts: int = 0
    lint_failures: int = 0
    outputs: dict[str, str] = field(default_factory=dict)


def load_dotenv(path: str | Path = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def run_pipeline(
    *,
    state: str = "ALL",
    input_csv: str | None = None,
    sample: bool = False,
    fetch: bool = False,
    baseline_maps_csv: str | None = None,
    enrichment_csv: str | None = None,
    since_days: int = 120,
    data_dir: str = "data",
    output_dir: str = "outputs",
    cache_path: str = "state/seen.db",
    include_seen: bool = False,
    reset_cache: bool = False,
    as_of: date | None = None,
    mark_seen: bool = True,
    sequencer: str = "instantly",
) -> PipelineResult:
    load_dotenv()
    as_of = as_of or date.today()
    sequencer = resolve_sequencer(sequencer)
    states = resolve_states(state)
    if input_csv and len(states) != 1:
        raise ValueError("--input-csv requires a single --state (FL, TX, or CA).")

    records: list[LicenseRecord] = []
    for code in states:
        adapter = get_adapter(code)
        csv_for_state = input_csv if input_csv else None
        records.extend(
            adapter.load(
                input_csv=csv_for_state,
                sample=sample or not fetch,
                fetch=fetch,
                data_dir=data_dir,
                since_days=since_days,
                as_of=as_of,
            )
        )

    result = PipelineResult(loaded=len(records))
    cache = SeenCache(cache_path)
    try:
        if reset_cache:
            cache.reset()
        unseen = cache.filter_new(records, include_seen=include_seen)
        result.unseen = len(unseen)

        listings = load_maps_baseline(baseline_maps_csv)
        unlisted, matched = isolate_unlisted(unseen, listings)
        result.unlisted = len(unlisted)
        result.maps_matched = len(matched)

        csv_rows = load_enrichment_csv(enrichment_csv)
        firecrawl_key = os.environ.get("FIRECRAWL_API_KEY", "")
        enriched: list[EnrichedPractice] = [
            enrich_record(record, csv_rows=csv_rows, firecrawl_key=firecrawl_key)
            for record in unlisted
        ]
        buckets = split_lanes(enriched)
        result.email_lane = len(buckets[EMAIL_LANE])
        result.free_lane = len(buckets[FREE_LANE])
        result.call_lane = len(buckets[CALL_LANE])

        drafts = generate_drafts(buckets[EMAIL_LANE] + buckets[FREE_LANE])
        lint_hits = lint_drafts(drafts)
        result.drafts = len(drafts)
        result.lint_failures = len(lint_hits)

        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        paths = {
            EMAIL_LANE: str(out / "new_practices_email_lane.csv"),
            FREE_LANE: str(out / "free_and_info_lane.csv"),
            CALL_LANE: str(out / "no_website_call_list.csv"),
            "drafts": str(out / "email_drafts.csv"),
            "summary": str(out / "run_summary.json"),
        }
        write_csv(paths[EMAIL_LANE], [item.to_row() for item in buckets[EMAIL_LANE]], LANE_FIELDS)
        write_csv(paths[FREE_LANE], [item.to_row() for item in buckets[FREE_LANE]], LANE_FIELDS)
        write_csv(paths[CALL_LANE], [item.to_row() for item in buckets[CALL_LANE]], LANE_FIELDS)
        primary = "instantly" if sequencer == "all" else sequencer
        write_csv(paths["drafts"], format_drafts(drafts, primary), fields_for(primary))
        if sequencer == "all":
            for name in export_targets("all"):
                extra = str(out / f"email_drafts_{name}.csv")
                write_csv(extra, format_drafts(drafts, name), fields_for(name))
                paths[f"drafts_{name}"] = extra
        Path(paths["summary"]).write_text(
            json.dumps(
                {
                    "loaded": result.loaded,
                    "unseen": result.unseen,
                    "unlisted": result.unlisted,
                    "maps_matched": result.maps_matched,
                    "email_lane": result.email_lane,
                    "free_and_info_lane": result.free_lane,
                    "no_website_call_list": result.call_lane,
                    "drafts": result.drafts,
                    "lint_failures": result.lint_failures,
                    "sequencer": sequencer,
                    "as_of": as_of.isoformat(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        result.outputs = paths

        if mark_seen:
            for record in unseen:
                cache.mark(record)
        if lint_hits:
            details = "; ".join(
                f"row {idx} {issue.field} {issue.rule}: {issue.detail}" for idx, issue in lint_hits
            )
            raise RuntimeError(f"Copy linter failed: {details}")
        return result
    finally:
        cache.close()
