> Current navigation: [documentation index](README.md) and [revised midterm](midterm_remediation_2026-11-07/README.md). The October 25 status descriptions below are historical.

# Project file index — October 25, 2026

Start here to locate the material used through the approved preliminary walking-distance matrix. All research code, inputs, reference documents, diagnostic evidence and current results found in the known task workspace are now represented by verified files within this project. Original external files were copied, not moved or deleted.

## Current accepted result

- [Matrix delivery folder](../outputs/approved_midterm_matrix_2026-10-25/): matrix, row/column keys, master data with flags, configuration, checksums, QA, maps and report.
- [Implementation report](../outputs/approved_midterm_matrix_2026-10-25/implementation_report.md).
- [Complete delivery ZIP](../outputs/approved_midterm_matrix_2026-10-25.zip).
- [Current artifact registry](current_artifacts.json): authoritative paths and stage status.
- [Decision log](decision_log.md) and [current decisions](cleaning_decisions.json): approved methodology and limitations.

The accepted matrix is 2,226 tracts × 431 properties, covering 8,594,727 residents. No optimization has been run. Earlier stage reports retain their historical pending/blocked status; they do not override the latest accepted matrix.

## Where things belong

| Location | Contents and role |
|---|---|
| `src/data/` | Reusable intake, cleaning, frozen-network QA and SVI-verification code; organization utility |
| `src/analysis/` | Spatial diagnostics, restrictions, crossing extraction, exception review, matrix construction and reporting |
| `src/archive/` | Earlier setup helpers, one-off investigations and code generators; historical evidence, not the active pipeline |
| `docs/references/` | Original proposal, revised integration plan and five supplied instruction/feedback/approval attachments |
| `docs/environment/` | Inventory of the GIS Python packages used in the original task runtime |
| `data/raw/` | Immutable source intake copies; no organization changes made here |
| `data/interim/core_66d52f0a53d01ca6/` | Completed SVI, tract, tract–SVI and Parks cleaning artifacts |
| `data/interim/osm_snapshot_20261018T174221Z/` | Preferred coherent frozen OSM graph, GPKG, archived source response and metadata |
| `outputs/<dated stage>/` | Preserved stage reports, tables, maps, configurations and QA evidence |
| `outputs/archive/legacy_workspace/` | Unique historical outputs, previews, logs and configuration-test results recovered from the original workspace |
| `work/` | Existing scratch material, left in place; its two code generators also have labeled archive copies |

The completed matrix package stays in its existing `outputs/` location because it is checksummed and referenced by approved artifacts. No gratuitous moves to `data/processed/` were made. The original root-level revised-plan document and older report also remain in place to preserve existing links.

## Pipeline provenance, in order

1. `src/data/clean_core.py`, `verify_core_results.py`, `verify_svi_provenance.py`: existing core cleaning and provenance. Do not rerun cleaning to use the matrix.
2. `src/data/refresh_osm.py`, `qa_frozen_network.py`: historical coherent network acquisition and verification. Do not redownload or overwrite the frozen source.
3. `src/analysis/integration_diagnostics.py`, `build_review_packet.py`: early integration screening and proposal review; original proposal is now `docs/references/DATA698_Proposal.docx`.
4. `approach_a_spatial_qa.py`, `audit_approach_routes.py`, `finish_approach_a.py`: initial crossing-proxy QA.
5. `focused_reachability.py`, `enrich_focused_evidence.py`, `package_focused_review.py`: restriction and missing-access investigation.
6. `build_midterm.py`, `midterm_integration.py`, `midterm_crossings.py`, `finalize_midterm_review.py`, `package_midterm_review.py`: accepted integration baseline, primary routing view and property screen.
7. `final_prematrix_exceptions.py`, `propose_origin_component_rule.py`, `audit_spatial_csv_crs.py`, `check_csv_crs_samples.py`, `render_final_exception_review.py`, `finish_final_prematrix_review.py`, `package_final_prematrix_review.py`: final exception and CRS evidence.
8. `approved_midterm_matrix.py`, `publish_approved_midterm_matrix.py`: exact approved eight corrections, four temporary holds, final QA, shortest-distance matrix and delivery.

Except for items explicitly prefixed `src/data/`, scripts in steps 3–8 are under `src/analysis/`. Read each script's arguments and stage restrictions before running it. Older scripts can overwrite historical reports or refer to original machine paths. Their presence is an audit record, not an instruction to rerun them. The current matrix constructor deliberately refuses to overwrite an existing matrix.

## Environment and loading the result

Use Python 3.12 with the pinned project `requirements.txt` and `requirements-diagnostics.txt`. The historical runtime inventory in `docs/environment/observed_gis_package_inventory.json` records installed package versions; it is not a newly tested dependency lockfile. Third-party library binaries, GitHub CLI executables, Python caches and Git metadata were not copied into the research archive. Python and its dependencies remain an environment requirement, not project research data. No download or fresh environment installation was performed during organization.

From the project root, with project dependencies installed:

```python
from pathlib import Path
import numpy as np

folder = Path('outputs/approved_midterm_matrix_2026-10-25')
with np.load(folder / 'preliminary_walking_distance_m.npz', allow_pickle=False) as saved:
    distance_m = saved['distance_m']
    tract_geoid = saved['GEOID']
    property_id = saved['GISPROPNUM']
```

Both models must share these exact arrays. Preserve positive infinity for disconnected pairs and keep GEOIDs as strings.

## Organization audit

[project_materials_manifest.csv](project_materials_manifest.csv) maps all 540 examined external/reference items to a project-relative location, with SHA-256 and copy status. Of these, 452 were already byte-identical to a project file; 88 files (14,458,876 bytes) were copied and verified. Deduplication avoided copying large existing network/data files again. The historical archive therefore contains only missing files; use the manifest to locate an old file's already-present counterpart. Use the dated canonical output packages for complete map galleries.

[project_organization_summary.json](project_organization_summary.json) records that all 683 previously existing non-cache project files were unchanged during the copy phase. Later edits only added navigation and organization documentation. Protected raw files, frozen graphs, accepted outputs and the current matrix package were not modified. No files were deleted, no analysis was rerun, and no Git commit or push was made.
