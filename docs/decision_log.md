# Decision log

## 2026-10-18 â€” Repository intake

- Created the requested structure and copied all supplied source files without renaming or transformation. Original download folders remain intact. Every copy is checked with SHA-256; docs/data_manifest.csv records one row per source file.
- Kept the complete frozen OSM bundle together under data/raw/osm/ as an immutable intake archive. Its GraphML/GeoPackage are already derived acquisition artifacts, not raw OSM entities; exact Overpass responses remain in source_cache/. No network regeneration was performed during repository setup.
- Established the 2020 Census tract, E_TOTPOP, and RPL_THEMES conventions from the supplied project instructions. Weight normalization, exclusions, missing-value handling, candidate eligibility, p values, and solver selection remain undecided.
- Population-weighted versus vulnerability-weighted p-median placement is the planned comparison. No accessibility calculations or optimization have been run in this repository.
- Adopted local-only raw data and generated outputs as the initial Git exclusion policy. No initial commit or remote publication before review of the tracking proposal.

## Data issues requiring resolution before analysis

- The supplied parks_access folder contains Walk-to-a-Park service-area MULTIPOLYGON CSV data and a Polygon shapefile (shape type 5). These are not park entrance points. Do not use them as point destinations or replace them silently.
- No separate ACS or community-district source files were found. Their directories are empty placeholders. Whether additional datasets are needed is a research decision.
- Census tracts and Parks Properties were supplied as CSV exports containing polygon geometry fields. They are preserved as received; no conversion was performed.
- Source URLs, vintages, licensing, geographic coverage, and suitability of non-OSM datasets require review against the supplied documentation. Dates in filenames are not assumed to be observation years.
- Researcher-constructed candidate sites must not be represented as official NYCEM sites.

## 2026-10-18 — Git/GitHub setup authorization

- User authorized the initial project-only commit and creation/push of a private GitHub repository named nyc-cdp-equity-efficiency.
- Reviewed the complete project, strengthened ignore rules, and verified all 40 intake hashes before staging. Raw data and generated artifacts remain excluded; no data/raw/ files were edited.
- Track project documentation, environment specifications, and folder placeholders. See git_tracking_review.md. main is the initial branch. Keep the remote private.
