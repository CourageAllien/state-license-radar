---
name: state-license-radar
description: Run or extend the State License Radar CLI for newly licensed med-aesthetics practices, three outreach lanes, and sequencer-ready drafts for Instantly, Smartlead, PlusVibe, or generic CSV.
---

# State License Radar

Use this skill when the user wants to run the radar, add a state adapter, refresh sample fixtures, or revise outbound drafts.

## Run the sample pipeline

```bash
pip install -e ".[dev]"
python -m state_license_radar run \
  --sample \
  --state ALL \
  --baseline-maps-csv data/sample_baseline_maps.csv \
  --enrichment-csv data/sample_enrichment.csv \
  --reset-cache \
  --as-of 2026-12-23 \
  --sequencer instantly
python -m state_license_radar lint outputs/email_drafts.csv
pytest -q
```

If a state portal rate-limits, stay on `--sample` or `--input-csv`. Do not hammer public search pages.

## Outputs to inspect

- `outputs/new_practices_email_lane.csv`
- `outputs/free_and_info_lane.csv` (keep gmail, yahoo, and info@ rows)
- `outputs/no_website_call_list.csv`
- `outputs/email_drafts.csv` (Instantly.ai by default; pass `--sequencer smartlead|plusvibe|generic|all`)

Drafts import into Instantly.ai, Smartlead, PlusVibe, or any CSV-based sequencer. This project never sends email.

## Extending adapters

Read `src/state_license_radar/adapters/base.py`, then copy an existing adapter. Parse only establishment licenses for medical aesthetics, cosmetology salons, and related facilities. Skip individual practitioner rows. Add tests in `tests/test_adapters.py`.

## Copy edits

Keep the angle: a short breakdown of how newer med spas in `{{state}}` set up booking, intake, and patient follow-ups from day one without duct-taping three separate tools together.

Do not mention scraping, license boards, DBPR, TDLR, DCA, or LLC filings. After edits, run:

```bash
python -m state_license_radar lint outputs/email_drafts.csv
pytest -q tests/test_linter.py
```

## Enrichment

Offline mode uses `--enrichment-csv`. Set `FIRECRAWL_API_KEY` in `.env` only when live web lookup is requested.
