# Cleaning and integration priorities

The user supplied review feedback on 2026-10-18. This operational plan supersedes the all-or-nothing release framing in the retained Word audit; it does not alter that reference document or raw datasets.

## Implement now

Validate raw-file checksums; clean SVI lexical/numeric fields and -999 sentinels; filter NYC by five county FIPS prefixes; preserve supplied ranks; clean tract keys; perform a validated one-to-one tract-left-SVI join; report both directions of unmatched keys. Retain all tracts, including the 11 populated tracts without overall SVI and the geometry-only tract 36085990100. No imputation or cohort selection.

Clean Parks attributes, profile categories, use one GISPROPNUM per preliminary property, and write geometry diagnostics and make_valid proposals to interim outputs. Keep all properties pending eligibility. No name/PARENTID dissolve or property-crosswalk approval ceremony is required for the identity mapping.

Run OSM structural QA and attempt a new coherent extraction. Preserve every component. Component counts describe the network; origin and entrance component membership will determine practical routing feasibility later.

## Decisions before accessibility or model comparison

- Common demand cohort and treatment of missing SVI ranks; preserve/flag/no-imputation is the interim policy.
- SVI ranking-universe provenance is now resolved: the full intake file is byte-identical to CDC's official New York 2022 extract. Interpret the supplied ranks within New York state, not nationally. Original download history is still unknown.
- Candidate categories, acreage rule, joint-jurisdiction handling, gardens/triangles, and missing-attribute treatment.
- Acceptance of the 14 Parks repair proposals after per-feature review of topology/area changes. No arbitrary area threshold is selected.
- Source CRS provenance and tract representative-point method. EPSG:4326 CSV interpretation and EPSG:2263 measurements are explicitly provisional diagnostics.
- Real park entrance data, entrance linkage and aggregation, snapping QA, and unreachable-demand treatment.

## Routing dependencies

The existing Walk-to-a-Park sources are service polygons. Do not convert their centroids/vertices to entrances. Candidate snapping, the tract-to-candidate cost matrix, and final accessibility analysis await real access points and the relevant research decisions. These dependencies do not block SVI/tract/Parks cleaning.

## Deferred

ACS is sensitivity-only and Community Districts are reporting-only. Their absence does not block the core pipeline or midterm preparation. No substitute geography is created.

## Run locally

From the project root with the pinned dependencies installed:

```powershell
python src/data/clean_core.py --root .
python src/data/qa_frozen_network.py --root .
python src/data/refresh_osm.py --root . --snapshot 2026-10-18T00:00:00Z
```

Derived datasets and QA live under data/interim/ and remain excluded from Git. No approved candidate or model-ready demand layer is produced while the corresponding rules in cleaning_decisions.json are null. Stage-specific readiness replaces a global cleaning block.
