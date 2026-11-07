# NYC CDP Equityâ€“Efficiency Capstone

DATA 698 project preparing a comparison of population-weighted and vulnerability-weighted p-median placement of researcher-constructed NYC CDP candidates. These candidates are not official NYCEM locations.

## Current status

**October 28 modeling is complete:** ten independently validated heuristic specifications, main comparisons at p=5/20/80, and alpha sensitivity at p=20. See [the methods and results report](outputs/modeling_2026-10-28/reports/midterm_methods_results.md), [paper tables](outputs/modeling_2026-10-28/reports/paper_tables.md), [figure gallery](outputs/modeling_2026-10-28/figure_gallery.html), and [code walkthrough](outputs/modeling_2026-10-28/reports/code_walkthrough.md). No solution is certified globally optimal. The time-limited full MILP attempt is reported separately. Run/reuse the complete modeling workflow from the project root with `python src/models/run_modeling.py`, using Python 3.12 and `requirements-modeling.txt`.

The following describes the preserved October 25 input baseline:

**READY FOR PRELIMINARY P-MEDIAN MODELING — October 25, 2026.** The approved walking-distance matrix contains 2,226 tracts, 431 candidate properties and 8,594,727 modeled residents. Optimization has not been run. Start with [the project file index](docs/project_file_index.md), [current artifact registry](docs/current_artifacts.json), and [matrix implementation report](outputs/approved_midterm_matrix_2026-10-25/implementation_report.md).

All 2,325 master tract rows, missing-rank/unmatched records, original assignments and protected raw/frozen inputs are preserved. Eight reviewed origin corrections and four temporary holds are implemented; the exact approved repairs, candidate screen and common cohort are documented in the decision log. Earlier stage descriptions below are historical and do not supersede the current result.

Missing historical scripts, reference attachments and supporting files have been copied into labeled project archive/reference folders. The [organization manifest](docs/project_materials_manifest.csv) records original locations and verified project copies; no existing data or output package was moved or overwritten.

The preferred frozen OSM network uses one coherent source response dated 2026-10-18T17:42:21Z, with 355,750 nodes and 1,097,026 directed edges. The derived approved primary routing view retains 1,088,860 directed arcs. The original mixed-date archive remains unchanged for provenance. Every included origin reaches at least one candidate; disconnected pairs remain explicit infinity values.

The supplied parks_access files are service-area polygons, not entrances. The approved preliminary matrix instead uses validated OSM pedestrian boundary-crossing proxies, never official entrance claims. ACS sensitivity and Community District reporting remain deferred. The matrix is complete; optimization remains unrun.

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
G = ox.load_graphml(Path("data/interim/osm_snapshot_20261018T174221Z/nyc_walk.graphml"))
```

Read tract GEOID/FIPS fields as strings. Use E_TOTPOP and RPL_THEMES only after documenting missing/sentinel-value treatment and tract compatibility.

## Data and Git

docs/data_manifest.csv records original path, repository path, size, hash, and intake notes for every copied file. Original paths are local provenance and may need redaction before public release.

The initial .gitignore excludes data contents and generated outputs while retaining directory placeholders. Documentation, code, and environment specifications are proposed for tracking; docs/git_tracking_proposal.csv gives file-level recommendations. The initial commit includes project documentation, environment specifications, and folder placeholders. Raw datasets and generated outputs remain local. The GitHub repository is intended to be private; review public-release suitability before changing visibility. See docs/git_tracking_review.md for the reviewed tracking policy.

Raw files are immutable intake artifacts. Write all transformations to interim/processed directories and record provenance. OSM is attributed to OpenStreetMap contributors under ODbL; consult the archived source documents for other dataset terms.

## Cleaning and verification

```powershell
python src/data/clean_core.py --root .
python src/data/verify_core_results.py --root . --core-dir data/interim/core_66d52f0a53d01ca6
```

Use docs/implementation_priorities.md for the distinction between ready cleaning work, research decisions, routing dependencies and deferred extensions. Geometry layers under interim are explicitly provisional, not accepted final candidate/demand layers.

## October 19 integration diagnostics

See [the evidence-backed integration review](outputs/integration_diagnostics_2026-10-19/integration_review.md) and [one-page decision register](outputs/integration_diagnostics_2026-10-19/one_page_decision_register.pdf). The packet includes proposed lookup configuration, threshold tests, maps and pending repair decisions. These are diagnostics, not accepted candidates or origins. Install requirements-diagnostics.txt to rerun the optional map/report programs. Core cleaning outputs and all raw files are unchanged.


## Provisional Approach A spatial QA (2026-10-19)

The project lead approved boundary-crossing proxy methodology and EPSG:32618 working QA. See `outputs/approach_a_spatial_qa_2026-10-19/implementation_report.md`, `map_gallery.html`, and `data_quality_summary.csv` (local generated artifacts, ignored by Git). Reusable scripts are `src/analysis/approach_a_spatial_qa.py`, `audit_approach_routes.py`, and `finish_approach_a.py`; run sequentially with `--root . --out outputs/approach_a_spatial_qa_2026-10-19`. The packet method document describes assumptions, preserved exceptions and exact remaining matrix gates. No candidate eligibility, repairs, cohort, origin or final matrix was approved. Graph-wide access restriction handling remains unresolved.


## Focused exception review (2026-10-19)

`outputs/focused_reachability_review_2026-10-19.zip` is the provisional self-contained evidence package: all 44 origin investigations, 12 property maps, 14 geometry-repair maps, source-specific access adjudication and a derived restricted routing graph. See the sibling output directory executive summary and report. No genuinely unreachable resident total is established; origin-connector and policy decisions still block the cost matrix. The source graph remains immutable and the conservative derived scenario is not adopted for the final comparison.


### Midterm integration — October 25

Approved rules are implemented in `outputs/midterm_integration_2026-10-25/`. Start with `executive_summary.md` and `map_gallery.html`. There are 431 routable candidate properties, but 12 additional principal-cohort tracts (49,540 residents) still fail origin/reachability QA. Source-CSV CRS and the structural origin-component refinement also remain unresolved. No matrix or optimization was produced; all integrated tracts and frozen inputs are preserved.


### Final pre-matrix exception review

See `outputs/final_prematrix_review_2026-10-25/executive_summary.md` and `map_gallery.html`. Source CRS is verified for active tract/Parks CSVs; 12 tracts /49,540 residents remain unresolved pending origin/treatment decisions. Proposed component rules and eight candidate-independent node alternatives have not been applied. No matrix was constructed.
