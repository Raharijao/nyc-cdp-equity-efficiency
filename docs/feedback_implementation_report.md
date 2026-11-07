# Feedback implementation report

The feedback was applied across the data pipeline, not only to the pedestrian network. Core cleaning is complete; unresolved research choices apply only to their dependent routing/modeling steps.

## Completed and checked

- All 40 raw-file checksums match the original intake. No raw files were changed or deleted.
- SVI: filtered the 5,394-row statewide file to 2,324 NYC tracts using county FIPS. Converted -999 numeric sentinels to null while retaining original values. Preserved all 11 populated missing-rank tracts (10,895 people), the 82 zero-population tracts, and the supplied valid ranks. No imputation, reranking, or modeling-cohort selection.
- Ranking provenance: the intake file is byte-identical to [CDC's official New York 2022 extract](https://svi.cdc.gov/Documents/Data/2022/csv/states/NewYork.csv). All 5,394 IDs, primary populations and five theme/overall ranks match. [CDC documents that individual-state downloads use within-state rankings](https://svi.cdc.gov/dataDownloads/data-download.html). This verifies New York state ranking interpretation; original download history is still unknown.
- Tracts: preserved all 2,325 geometries and canonical 11-character GEOIDs. The one-to-one left join has 2,324 matches, one geometry-only tract (36085990100), and no SVI-only records. The unmatched tract retains null population/rank, not invented zeros.
- Parks: cleaned attributes and profiled categories for all 2,061 unique GISPROPNUM properties. Kept MAPPED categorical and normalized true/false text with missingness retained. No dissolving, suffix stripping, or candidate filtering.
- Parks geometry: wrote 14 valid make_valid proposals to interim data, with original WKT/hash, validity reasons, part/hole changes and provisional area deltas. None is accepted as candidate geometry. Areas use an explicitly provisional lon/lat-to-EPSG:2263 interpretation; CRS provenance remains unresolved.
- Original OSM structural QA passes, with 3,225 weak/strong components and zero invalid/nonpositive lengths. Components are descriptive QA; actual origin/entrance routing feasibility has not been evaluated.
- New coherent OSM network: one combined walking/shared-path response, source timestamp **2026-10-18T17:42:21Z**. It contains **355,750 nodes** and **1,097,026 directed edges**, with **3,216 components** retained. GraphML reload, finite positive lengths, five-borough coverage and all nine crossing-route screens passed. No artificial/ferry links were added. Exact query, source response, metadata, GraphML, GeoPackage and checksums are archived together.
- Independent output checks and a repeat run passed with identical cleaned CSV hashes and semantic results. Source files, original tract geometry strings and all valid supplied SVI ranks remain unchanged.

## Use these outputs

The authoritative paths for this implementation are in `docs/current_artifacts.json`.

- Core intermediates: `data/interim/core_66d52f0a53d01ca6/`
- Preferred coherent network: `data/interim/osm_snapshot_20261018T174221Z/nyc_walk.graphml`
- Original mixed-date network remains untouched under `data/raw/osm/`; use it for historical provenance, not as the preferred network for new analysis.
- Reusable code: `src/data/clean_core.py`, `verify_core_results.py`, `verify_svi_provenance.py`, `qa_frozen_network.py`, and `refresh_osm.py`.

Earlier attempted-run folders are retained for traceability. The artifact map identifies the successful current versions. Derived data and network files remain ignored by Git.

## Decisions still needed for the relevant next stages

Choose a common model-cohort/missing-rank policy; candidate categories, minimum acreage and joint-site handling; repair acceptance; CSV CRS confirmation; and tract-origin method. Actual park entrance points, entrance linkage/aggregation and snapping rules are required before candidate routing and a cost matrix. Service-area polygons are not entrances. None of these remaining choices prevents the completed cleaning work.

ACS sensitivity and Community District reporting remain deferred. No accessibility matrix or optimization has been run. The reference Word audit was preserved; `docs/implementation_priorities.md` supplies the revised operational priorities. Source/documentation changes are local and have not been committed or pushed in this task.
