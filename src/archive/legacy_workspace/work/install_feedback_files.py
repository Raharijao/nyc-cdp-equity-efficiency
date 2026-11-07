from pathlib import Path
import json,shutil
work=Path(__file__).resolve().parent
root=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
for name in ['clean_core.py','refresh_osm.py','qa_frozen_network.py']:
    shutil.copy2(work/name,root/'src/data'/name)
config={'schema_version':'1.0','policy_source':'User supplied review feedback on 2026-10-18','allowed_now':['immutable_input_checksum_validation','svi_cleaning_without_reranking_or_imputation','nyc_fips_filter','tract_key_cleaning_and_one_to_one_left_join','parks_attribute_cleaning','identity_property_crosswalk','interim_geometry_repair_proposals_only','osm_structural_qa','new_coherent_osm_acquisition_without_raw_overwrite'],'missing_svi_rank_handling':{'preserve':True,'flag':'rank_unavailable','impute':False,'final_model_cohort':None},'park_property_grouping':'one GISPROPNUM per preliminary property; no dissolving or suffix stripping','candidate_filter':None,'park_geometry_repair_acceptance':None,'csv_crs_provenance_verification':None,'tract_origin_method':None,'candidate_entrance_source':None,'snap_thresholds':None,'multiple_entrance_aggregation_rule':None,'unreachable_demand_modeling_rule':None,'svi_ranking_universe':None,'acs':'deferred_sensitivity_only','community_districts':'deferred_reporting_only','optimization_authorized':False}
(root/'docs/cleaning_decisions.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
(root/'docs/implementation_priorities.md').write_text('''# Cleaning and integration priorities

The user supplied review feedback on 2026-10-18. This operational plan supersedes the all-or-nothing release framing in the retained Word audit; it does not alter that reference document or raw datasets.

## Implement now

Validate raw-file checksums; clean SVI lexical/numeric fields and -999 sentinels; filter NYC by five county FIPS prefixes; preserve supplied ranks; clean tract keys; perform a validated one-to-one tract-left-SVI join; report both directions of unmatched keys. Retain all tracts, including the 11 populated tracts without overall SVI and the geometry-only tract 36085990100. No imputation or cohort selection.

Clean Parks attributes, profile categories, use one GISPROPNUM per preliminary property, and write geometry diagnostics and make_valid proposals to interim outputs. Keep all properties pending eligibility. No name/PARENTID dissolve or property-crosswalk approval ceremony is required for the identity mapping.

Run OSM structural QA and attempt a new coherent extraction. Preserve every component. Component counts describe the network; origin and entrance component membership will determine practical routing feasibility later.

## Decisions before accessibility or model comparison

- Common demand cohort and treatment of missing SVI ranks; preserve/flag/no-imputation is the interim policy.
- SVI percentile ranking-universe provenance; statewide coverage alone does not establish the comparison universe.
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
''',encoding='utf-8')
agents=root/'AGENTS.md'
agents.write_text(agents.read_text()+'''\n## Feedback applied on 2026-10-18

- Missing entrances block routing and candidate access-point creation, not SVI/tract/Parks cleaning or graph QA.
- Preserve populated tracts with unavailable ranks; flag rank_unavailable, do not impute, and defer the common modeling cohort.
- One GISPROPNUM is one preliminary property for this snapshot. No extra grouping approval is needed for an identity crosswalk.
- Geometry repairs may be proposed in interim outputs; do not accept them as candidate geometry or choose eligibility rules without the research decision.
- Component counts alone are not a methodological failure. Assess actual origin/access component assignments when those points are available.
- ACS sensitivity and Community District reporting are deferred. Use docs/implementation_priorities.md and cleaning_decisions.json for stage-specific dependencies.
- A new coherent OSM acquisition is authorized as a separate interim version. Preserve the original mixed-date raw archive and report the new source timestamp honestly; do not silently promote failed or stale acquisitions.
''',encoding='utf-8')
print('Installed core cleaning and QA scripts, decision configuration and revised priorities.')
