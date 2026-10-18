# NYC CDP Equityâ€“Efficiency Capstone

DATA 698 project preparing a comparison of population-weighted and vulnerability-weighted p-median placement of researcher-constructed NYC CDP candidates. These candidates are not official NYCEM locations.

## Current status

Repository scaffolding and file intake are complete. Files were copied unchanged from the existing download folder and SHA-256 verified. The original files remain intact. Dataset cleaning, joins, accessibility matrices, and optimization have not started.

The frozen OSM network has 355,757 nodes and 1,096,928 directed edges, with all five boroughs represented. Its documented method adds explicitly pedestrian-permitted cycleways to the OSMnx walk filter. Read data/raw/osm/README.txt, network_metadata.json, and validation_report.txt before use.

**Data gap:** data/raw/parks_access/ contains service-area polygons, not entrance points. Separate ACS and community-district datasets were not found. Resolve these issues before destination routing; see docs/decision_log.md.

## Layout

```text
docs/                 Decisions, file manifest, proposed Git tracking
data/raw/svi/         SVI CSV and supplied documentation
data/raw/census_tracts/ 2020 tract CSV geometry export and documentation
data/raw/parks/       Parks Properties CSV and data dictionary
data/raw/parks_access/ Walk-to-a-Park service-area files (not entrances)
data/raw/community_districts/  Empty pending data/research review
data/raw/acs/         Empty pending data/research review
data/raw/osm/         Complete frozen OSM network acquisition bundle
data/interim/         Intermediate derived data
data/processed/       Analysis-ready derived data
notebooks/            Exploratory work
src/data/             Reusable intake and validation code
src/features/         Demand/candidate construction and accessibility code
src/models/           Future optimization code
src/analysis/         Future comparison and interpretation code
outputs/figures/      Figures
outputs/maps/         Maps
outputs/tables/       Tables
outputs/model_results/ Optimization results
```

## Python setup (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The dependencies are pinned to the archived network's data/network packages. This setup has not been installed or tested as a new environment during repository intake. An optimization solver will be chosen separately.

Load the saved graph from the project root without another download:

```python
from pathlib import Path
import osmnx as ox
G = ox.load_graphml(Path("data/raw/osm/nyc_walk_2026-10-18.graphml"))
```

Read tract GEOID/FIPS fields as strings. Use E_TOTPOP and RPL_THEMES only after documenting missing/sentinel-value treatment and tract compatibility.

## Data and Git

docs/data_manifest.csv records original path, repository path, size, hash, and intake notes for every copied file. Original paths are local provenance and may need redaction before public release.

The initial .gitignore excludes data contents and generated outputs while retaining directory placeholders. Documentation, code, and environment specifications are proposed for tracking; docs/git_tracking_proposal.csv gives file-level recommendations. The initial commit includes project documentation, environment specifications, and folder placeholders. Raw datasets and generated outputs remain local. The GitHub repository is intended to be private; review public-release suitability before changing visibility. See docs/git_tracking_review.md for the reviewed tracking policy.

Raw files are immutable intake artifacts. Write all transformations to interim/processed directories and record provenance. OSM is attributed to OpenStreetMap contributors under ODbL; consult the archived source documents for other dataset terms.
