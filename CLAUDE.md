# CLAUDE.md

This repository is a portable Python CLI for the State Licensing and Registry Radar playbook. Use sample or downloaded CSVs first. Live portal fetches are optional and fall back to fixtures.

## Layout

- `src/state_license_radar/adapters/base.py`: shared loader, date window, CSV/sample/fetch behavior
- `src/state_license_radar/adapters/florida_dbpr.py`: Florida DBPR cosmetology extract
- `src/state_license_radar/adapters/texas_tdlr.py`: Texas TDLR cosmetology establishments
- `src/state_license_radar/adapters/california_dca.py`: California DCA Barbering and Cosmetology establishments
- `src/state_license_radar/maps_diff.py`: normalized name + city/ZIP match against a Maps/Overture CSV
- `src/state_license_radar/enrich.py`: offline CSV enrichment and optional Firecrawl v2 lookup
- `src/state_license_radar/lanes.py`: three outreach lanes
- `src/state_license_radar/cache.py`: SQLite `state/seen.db`
- `src/state_license_radar/copygen.py`, `sequencer.py`, and `linter.py`: sequencer-agnostic drafts and copy guardrails
- `src/state_license_radar/cli.py`: CLI entrypoint

## Adapter pattern

Each adapter subclasses `StateAdapter` and implements `parse_row()`. `load()` reads `--input-csv`, a sample file, or an optional public download, then keeps establishment licenses inside `--since-days`. Recently transferred records are those with an older original issue date and a recent effective date.

To add a state:

1. Create `adapters/<state>_<agency>.py` with a `StateAdapter` subclass.
2. Map that agency's public CSV headers onto `LicenseRecord`.
3. Register the class in `adapters/__init__.py`.
4. Add a realistic sample CSV under `data/` and adapter tests.

## CLI

```bash
pip install -e ".[dev]"

python -m state_license_radar run --sample --state ALL \
  --baseline-maps-csv data/sample_baseline_maps.csv \
  --enrichment-csv data/sample_enrichment.csv \
  --reset-cache --as-of 2026-12-23 --sequencer instantly

python -m state_license_radar run --sample --sequencer all --reset-cache --as-of 2026-12-23 \
  --baseline-maps-csv data/sample_baseline_maps.csv \
  --enrichment-csv data/sample_enrichment.csv

python -m state_license_radar run --state TX --input-csv path/to/tdlr.csv \
  --baseline-maps-csv path/to/maps.csv --sequencer smartlead

python -m state_license_radar lint outputs/email_drafts.csv
pytest -q
```

Useful flags: `--fetch`, `--since-days`, `--include-seen`, `--reset-cache`, `--output-dir`, `--cache-path`, `--sequencer instantly|smartlead|plusvibe|generic|all`.

Draft CSVs are compatible with Instantly.ai, Smartlead, PlusVibe, and any CSV-based sequencer. Default export is Instantly.ai.

## Environment

Copy `.env.example` to `.env`.

- `FIRECRAWL_API_KEY`: optional. When set, missing website/phone/email fields are looked up with Firecrawl `POST https://api.firecrawl.dev/v2/search`. When unset, the pipeline stays in offline/CSV mode.

Never commit `.env`.

## Copy rules

Drafts must:

- stay draft-only and never send email
- use the info-chip angle about booking, intake, and patient follow-ups for newer med spas in `{{state}}`
- never mention scraping, state license boards, or LLC filings
- contain no emoji
- contain no em dashes or en dashes
- never put `$` before prices

Run the linter after any copy change.

## Tests

`pytest -q` covers adapters, Maps diffing, the three contact lanes, SQLite dedup, copy generation, sequencer CSV layouts, and the linter. Keep sample dates compatible with `--as-of 2026-12-23` or update both together.
