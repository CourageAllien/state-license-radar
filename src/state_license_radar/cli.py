"""CLI entrypoint for State License Radar."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from state_license_radar.csvutil import read_csv_rows
from state_license_radar.linter import lint_drafts
from state_license_radar.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="state-license-radar",
        description=(
            "Find newly licensed med-aesthetics practices, split outreach lanes, "
            "and write sequencer-ready drafts for Instantly, Smartlead, PlusVibe, "
            "or any CSV sequencer. Draft-only: this tool never sends email."
        ),
    )
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="Run the license radar pipeline")
    run.add_argument("--state", default="ALL", help="FL, TX, CA, or ALL (default: ALL)")
    run.add_argument("--input-csv", help="Downloaded state CSV export for a single --state")
    run.add_argument(
        "--sample",
        action="store_true",
        help="Use bundled sample CSVs (default when --fetch is not set)",
    )
    run.add_argument(
        "--fetch",
        action="store_true",
        help="Attempt public state downloads, then fall back to sample files",
    )
    run.add_argument("--baseline-maps-csv", help="Google Maps or Overture baseline CSV")
    run.add_argument("--enrichment-csv", help="Offline enrichment CSV with website/phone/email")
    run.add_argument("--since-days", type=int, default=120, help="Lookback window for new or transferred licenses")
    run.add_argument("--data-dir", default="data")
    run.add_argument("--output-dir", default="outputs")
    run.add_argument("--cache-path", default="state/seen.db")
    run.add_argument("--include-seen", action="store_true", help="Do not skip licenses already in SQLite")
    run.add_argument("--reset-cache", action="store_true", help="Clear the SQLite seen cache before running")
    run.add_argument("--as-of", help="Override today's date (YYYY-MM-DD) for reproducible runs")
    run.add_argument(
        "--sequencer",
        default="instantly",
        choices=["instantly", "smartlead", "plusvibe", "generic", "all"],
        help="Draft CSV layout (default: instantly). Use 'all' to write every format.",
    )

    lint = sub.add_parser("lint", help="Lint a drafts CSV without sending anything")
    lint.add_argument("path", nargs="?", default="outputs/email_drafts.csv")

    parser.set_defaults(command="run")
    return parser


def _parse_as_of(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "run"

    if command == "lint":
        path = Path(args.path)
        if not path.exists():
            print(f"Drafts file not found: {path}", file=sys.stderr)
            return 2
        rows = read_csv_rows(path)
        issues = lint_drafts(rows)
        if issues:
            for idx, issue in issues:
                print(f"row {idx} {issue.field} [{issue.rule}] {issue.detail}")
            return 1
        print(f"Lint passed for {len(rows)} drafts in {path}")
        return 0

    try:
        result = run_pipeline(
            state=args.state,
            input_csv=args.input_csv,
            sample=args.sample or not args.fetch,
            fetch=args.fetch,
            baseline_maps_csv=args.baseline_maps_csv,
            enrichment_csv=args.enrichment_csv,
            since_days=args.since_days,
            data_dir=args.data_dir,
            output_dir=args.output_dir,
            cache_path=args.cache_path,
            include_seen=args.include_seen,
            reset_cache=args.reset_cache,
            as_of=_parse_as_of(args.as_of),
            sequencer=args.sequencer,
        )
    except Exception as exc:  # noqa: BLE001 - CLI surface
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(
        "Radar run complete: "
        f"loaded={result.loaded} unseen={result.unseen} unlisted={result.unlisted} "
        f"email_lane={result.email_lane} free_and_info={result.free_lane} "
        f"call_list={result.call_lane} drafts={result.drafts} sequencer={args.sequencer}"
    )
    for label, path in result.outputs.items():
        print(f"  {label}: {path}")
    print("Draft-only: no email was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
