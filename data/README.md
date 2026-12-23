# Sample data

These files let the pipeline run without hitting state portals.

- `sample_fl_dbpr.csv`: Florida DBPR cosmetology licensee layout
- `sample_tx_tdlr.csv`: Texas TDLR establishment layout, with issue dates for the lookback window
- `sample_ca_dca.csv`: California DCA public information layout
- `sample_baseline_maps.csv`: Google Maps / Overture style baseline used to drop practices already listed
- `sample_enrichment.csv`: offline website, phone, and email enrichment

Each state file includes new establishments, a recently transferred location, a Maps-listed practice, an older license, and an individual license that adapters skip.
