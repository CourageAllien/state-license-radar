# State License Radar

Portable Python CLI for a med-aesthetics / local-SMB outbound playbook. It loads newly issued or recently transferred establishment licenses from Florida DBPR, Texas TDLR, and California DCA exports, drops practices already listed on a Google Maps or Overture baseline, enriches contact fields, splits three outreach lanes, and writes sequencer-ready drafts for Instantly.ai, Smartlead, PlusVibe, or any CSV-based sequencer.

The tool is draft-only. It never sends email.

## What it produces

| File | Purpose |
| --- | --- |
| `outputs/new_practices_email_lane.csv` | Custom-domain emails |
| `outputs/free_and_info_lane.csv` | `gmail.com`, `yahoo.com`, and `info@` addresses, preserved and flagged |
| `outputs/no_website_call_list.csv` | Phone present, no website yet |
| `outputs/email_drafts.csv` | Sequencer-ready subject and body drafts (`--sequencer`, default Instantly.ai) |
| `state/seen.db` | SQLite cache of license records already processed |

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env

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

`--sample` is the reliable path when a state portal rate-limits. You can also pass a downloaded export:

```bash
python -m state_license_radar run \
  --state FL \
  --input-csv /path/to/COSMETOLOGYLICENSE_1.csv \
  --baseline-maps-csv data/sample_baseline_maps.csv \
  --enrichment-csv data/sample_enrichment.csv
```

## Pipeline

1. **Adapters** in `src/state_license_radar/adapters/` parse each state's public CSV layout into a shared `LicenseRecord`.
2. **Lookback** keeps licenses whose original issue date, or later effective/transfer date, falls inside `--since-days`.
3. **SQLite dedup** skips cache keys already stored in `state/seen.db`.
4. **Maps diff** uses normalized practice name plus city or ZIP against `--baseline-maps-csv`.
5. **Enrichment** fills website, domain, phone, and email from `--enrichment-csv`. If `FIRECRAWL_API_KEY` is set, Firecrawl v2 search fills remaining gaps.
6. **Lane split** writes the three CSVs above.
7. **Copy generation** writes drafts that talk about booking, intake, and follow-up setup for newer med spas. `--sequencer` formats `email_drafts.csv` for Instantly.ai, Smartlead, PlusVibe, or a generic CSV import. A built-in linter blocks emoji, em/en dashes, `$` before prices, and source-leak phrases.

## Sequencer exports

`--sequencer` accepts `instantly` (default), `smartlead`, `plusvibe`, `generic`, or `all`.

| Sequencer | Standard headers | Custom / extra columns |
| --- | --- | --- |
| Instantly.ai | `email`, `first_name`, `last_name`, `company_name`, `website`, `subject`, `body` | `city`, `state`, `phone`, `lane` |
| Smartlead | `email`, `first_name`, `last_name`, `company_name`, `website`, `phone_number`, `location` | `subject`, `body`, `city`, `state`, `lane` |
| PlusVibe | `email`, `first_name`, `last_name`, `company_name`, `city`, `state`, `phone`, `website` | `lane`, `subject`, `body`, `lint_status` |
| Generic CSV | `email`, `first_name`, `last_name`, `company_name`, `website`, `phone`, `city`, `state`, `subject`, `body` | `lane`, `lint_status` |

`--sequencer all` writes `email_drafts.csv` in the Instantly layout and also writes `email_drafts_instantly.csv`, `email_drafts_smartlead.csv`, `email_drafts_plusvibe.csv`, and `email_drafts_generic.csv`. Import the file into your sequencer yourself. This tool never sends email.

## State sources

- Florida DBPR cosmetology licensee extract: [Cosmetology public records](https://www2.myfloridalicense.com/cosmetology/public-records/)
- Texas TDLR all licenses: [data.texas.gov TDLR All Licenses](https://data.texas.gov/dataset/TDLR-All-Licenses/7358-krk7)
- California DCA public licensee files: [DCA public information](https://www.dca.ca.gov/consumers/public_info/)

Download a fresh export when you want live data, then run with `--input-csv`. `--fetch` will try the public download URLs and fall back to the bundled samples if a portal is unavailable.

## Copy rules

Drafts use a subtle info-chip angle: a short breakdown of how newer med spas in `{{state}}` set up booking, intake, and patient follow-ups from day one without duct-taping three separate tools together.

Do not mention scraping, state license boards, or LLC filings in outbound copy. The linter enforces that, plus:

- no emoji
- no em dashes or en dashes
- no `$` before prices

## Claude Code

See `CLAUDE.md` and `.claude/skills/state-license-radar/SKILL.md` for adapter notes, CLI commands, and extension steps.

## Optional GitHub Action

`.github/workflows/weekly-license-radar.yml` is `workflow_dispatch` only. A weekly cron is included but commented out.
