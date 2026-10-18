# Git tracking review — 2026-10-18

The entire project tree, existing ignore rules, and intake manifest were reviewed before the initial commit. All 40 source-file checksums matched the intake manifest. No local datasets were deleted or modified.

## Included in the initial commit

- README.md, AGENTS.md, .gitignore, and requirements.txt.
- docs/data_manifest.csv, docs/decision_log.md, docs/git_tracking_proposal.csv, and this review.
- Existing .gitkeep placeholders under data/, notebooks/, src/, outputs/, and docs/.

## Excluded from GitHub

- All 40 raw intake files under data/raw/: SVI CSV/documentation, tract geometry CSV/documentation, Parks Properties CSV/dictionary, Walk-to-a-Park service-area shapefile components/CSV/dictionary, and the complete OSM bundle.
- All contents of data/interim/, data/processed/, and outputs/ except folder placeholders.
- Python environments/caches, notebook checkpoints, editor/OS state, .env files, private keys, and logs.
- Backup extension rules protect GIS/network exports, raster data, binary matrices, archives, and serialized data outside the data directories.

Largest excluded artifacts: GraphML 464,651,564 bytes; GeoPackage 327,122,944 bytes; raw OSM Overpass JSON 180,354,325 bytes. Total raw intake: 996,482,240 bytes. No Git LFS uploads are needed for this initial commit.

The manifest intentionally contains local source paths and hashes for provenance. The repository must remain private for now. No raw dataset publication is authorized by the initial repository setup.
