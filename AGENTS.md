# Project instructions

This repository contains a DATA 698 capstone comparing equity and efficiency in NYC CDP candidate placement.

- Preserve files under data/raw/ as exact intake copies. Do not modify, rename, transform, unzip, clean, convert, or overwrite raw datasets without explicit user approval.
- Write derived data to data/interim/ or data/processed/ and record provenance.
- Use Python; notebooks are for exploration and src/ is for reusable code.
- Use project-relative paths. Treat tract FIPS/GEOID values as strings to preserve leading zeros.
- Do not substitute datasets or geographies without explicit approval.
- The optimization unit is the 2020 Census tract. Use E_TOTPOP as the primary SVI population field and RPL_THEMES as the primary vulnerability field, subject to documenting valid values and missing-data treatment before modeling.
- Researcher-constructed CDP candidates are not official NYCEM sites.
- data/raw/parks_access/ currently holds Walk-to-a-Park service-area polygons, not park entrance points. Do not use these polygons as point access locations.
- Keep the archived OSM graph fixed for comparisons; retain disconnected components and document the pedestrian-cycleway supplement. Do not silently redownload or repair raw network files.
- Do not commit raw datasets, large OSM/network files, generated matrices, or generated results without explicit approval. Review docs/git_tracking_proposal.csv first.
- Record methodological decisions in docs/decision_log.md and new datasets in docs/data_manifest.csv. Do not invent provenance, dataset years, official status, or research decisions.
