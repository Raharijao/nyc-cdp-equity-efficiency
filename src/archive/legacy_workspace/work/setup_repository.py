from pathlib import Path
import shutil,hashlib,csv,json,datetime
SRC=Path(r'C:\Users\rahar\Desktop\Fall 2026\data')
ROOT=Path(__file__).resolve().parent.parent/'outputs/nyc-cdp-equity-efficiency'
mapping={'CDCATSDR_SVI_2022':'svi','NYC_2020_Census_Tracts':'census_tracts','NYC_Parks_Properties':'parks','NYC_Parks_access_points_Walk_to_a_Park':'parks_access','OpenStreetMap_pedestrian_network':'osm'}
folders=['docs','data/interim','data/processed','notebooks','src/data','src/features','src/models','src/analysis','outputs/figures','outputs/maps','outputs/tables','outputs/model_results']+['data/raw/'+x for x in ['svi','census_tracts','parks','parks_access','community_districts','acs','osm']]
for folder in folders:
    p=ROOT/folder;p.mkdir(parents=True,exist_ok=True);(p/'.gitkeep').touch()
rows=[]
for source_dir,category in mapping.items():
    for p in sorted((SRC/source_dir).rglob('*')):
        if not p.is_file():continue
        relative=Path('data/raw')/category/p.relative_to(SRC/source_dir)
        dest=ROOT/relative;dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():raise RuntimeError(f'Refusing overwrite: {dest}')
        shutil.copy2(p,dest)
        def digest(path):
            with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
        sha=digest(p)
        assert sha==digest(dest),str(p)
        note='Intake archive; contents copied unchanged; scientific suitability not established.'
        if category=='parks_access':note='SERVICE-AREA POLYGONS, not park entrances/access points. Folder label preserved only as intake category; not routing destinations.'
        if category=='osm':note='Frozen OSM acquisition bundle, including derived network and exact source responses; preserved unchanged from prior task.'
        rows.append({'category':category,'repository_path':relative.as_posix(),'original_path':str(p),'bytes':p.stat().st_size,'sha256':sha,'intake_date':'2026-10-18','source_reference':'See adjacent downloaded documentation; source URL not independently verified' if category!='osm' else 'https://www.openstreetmap.org/copyright','status':'copied_and_sha256_verified','notes':note})
with (ROOT/'docs/data_manifest.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(ROOT/'AGENTS.md').write_text('''# Project instructions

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
''',encoding='utf-8')
(ROOT/'.gitignore').write_text('''# Data and generated outputs remain local; track directory placeholders only.
/data/**
!/data/**/
!/data/**/.gitkeep
/outputs/**
!/outputs/**/
!/outputs/**/.gitkeep

# Python and notebook artifacts
__pycache__/
*.py[cod]
.venv/
venv/
.ipynb_checkpoints/
.pytest_cache/
.ruff_cache/
*.egg-info/
build/
dist/

# Credentials and machine-specific state
.env
.env.*
!.env.example
.DS_Store
Thumbs.db
desktop.ini
.idea/
.vscode/
''',encoding='utf-8')
# Versions actually used to build the frozen OSM network; no optimizer selected yet.
req=(SRC/'OpenStreetMap_pedestrian_network/requirements.txt').read_text()
(ROOT/'requirements.txt').write_text('# Core data/network packages pinned to the archived OSM build.\n# Python 3.12 recommended. No optimization solver selected yet.\n'+req,encoding='utf-8')
(ROOT/'docs/decision_log.md').write_text('''# Decision log

## 2026-10-18 — Repository intake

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
''',encoding='utf-8')
(ROOT/'README.md').write_text('''# NYC CDP Equity–Efficiency Capstone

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
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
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

The initial .gitignore excludes data contents and generated outputs while retaining directory placeholders. Documentation, code, and environment specifications are proposed for tracking; docs/git_tracking_proposal.csv gives file-level recommendations. No files have been staged or committed, and no GitHub remote has been created. Review the proposal and public-release suitability before publishing.

Raw files are immutable intake artifacts. Write all transformations to interim/processed directories and record provenance. OSM is attributed to OpenStreetMap contributors under ODbL; consult the archived source documents for other dataset terms.
''',encoding='utf-8')
proposal=[]
for row in rows:
    proposal.append({'path':row['repository_path'],'bytes':row['bytes'],'proposed_tracking':'No (initial policy)','reason':'Immutable source intake; retain locally. Consider selected small source CSVs only after provenance/license and public-release review.' if row['category']!='osm' else 'Large/reproducible frozen network bundle; retain locally with manifest and checksums.'})
for p in sorted(ROOT.rglob('*')):
    if p.is_file() and not str(p.relative_to(ROOT)).startswith('data') and p.name!='.gitkeep':
        proposal.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'proposed_tracking':'Yes (review before commit)','reason':'Project documentation or environment specification; inspect local-path provenance before public release.'})
with (ROOT/'docs/git_tracking_proposal.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['path','bytes','proposed_tracking','reason']);w.writeheader();w.writerows(proposal)
print(json.dumps({'project':str(ROOT),'copied_files':len(rows),'copied_bytes':sum(r['bytes'] for r in rows),'all_sha256_checks_passed':True},indent=2))
