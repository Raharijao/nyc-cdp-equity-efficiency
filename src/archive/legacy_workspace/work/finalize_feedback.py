from pathlib import Path
import json,csv,hashlib,shutil,sqlite3
root=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
core=root/'data/interim/core_66d52f0a53d01ca6'
qa=json.loads((core/'data_quality_summary.json').read_text(encoding='utf-8'))
repeat=json.loads((core/'reproducibility_check.json').read_text(encoding='utf-8'))
assert qa['overall_status']=='CORE_CLEANING_PASS_ANALYTICAL_DECISIONS_PENDING' and repeat['status']=='PASS'
network=root/'data/interim/osm_snapshot_20261018T174221Z'
nm=json.loads((network/'network_metadata.json').read_text(encoding='utf-8'))
assert nm['status']=='ACQUIRED_AND_STRUCTURALLY_VERIFIED' and nm['source_responses_used']==1 and not nm['source_mixing']
assert nm['graphml_reload_passed'] and nm['nonpositive_or_invalid_lengths']==0
assert all(r['route_found'] for r in nm['crossing_routes'].values())
expected_names={'Brooklyn Bridge':['Brooklyn Bridge'],'Manhattan Bridge':['Manhattan Bridge'],'Williamsburg Bridge':['Williamsburg Bridge'],'Queensboro Bridge':['Queensboro'],'High Bridge':['High Bridge'],'Broadway Bridge':['Broadway'],'Pulaski Bridge':['Pulaski'],'Marine Parkway Bridge':['Flatbush Avenue Greenway','Marine Parkway'],'Cross Bay Bridge':['Cross Bay Bridge']}
for label,terms in expected_names.items():
    names=' '.join(nm['crossing_routes'][label]['all_names_on_route'])
    assert any(term in names for term in terms),'Crossing route detours from expected named path: '+label
with sqlite3.connect(f'file:{(network/"nyc_walk.gpkg").as_posix()}?mode=ro',uri=True) as c:
    assert c.execute('SELECT count(*) FROM nodes').fetchone()[0]==nm['nodes']
    assert c.execute('SELECT count(*) FROM edges').fetchone()[0]==nm['directed_edges']
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for name,digest in json.loads((network/'checksums.json').read_text(encoding='utf-8')).items():assert sha(network/name)==digest,name
rel=lambda p:p.relative_to(root).as_posix()
artifacts={'core_directory':rel(core),'core_quality_summary':rel(core/'data_quality_summary.json'),'core_reproducibility_check':rel(core/'reproducibility_check.json'),'svi_rank_provenance':'data/interim/svi_rank_provenance/rank_universe_verification.json','preferred_network_graphml':rel(network/'nyc_walk.graphml'),'preferred_network_gpkg':rel(network/'nyc_walk.gpkg'),'preferred_network_metadata':rel(network/'network_metadata.json'),'original_network_qa':'data/interim/osm_original_qa/network_structural_qa.json','raw_archive_unchanged':True,'spatial_acceptance':'provisional_CSV_CRS_and_repair_acceptance_pending','routing_readiness':'pending_actual_entrances_and_research_rules','modeling_readiness':'pending_common_cohort_and_candidate_eligibility'}
(root/'docs/current_artifacts.json').write_text(json.dumps(artifacts,indent=2),encoding='utf-8')
csv_path=root/'docs/data_manifest.csv'
with csv_path.open(encoding='utf-8',newline='') as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
originals=[r for r in rows if r['repository_path'].startswith('data/raw/')]
for row in originals:assert sha(root/row['repository_path'])==row['sha256']
known={r['repository_path']:r for r in rows}
groups=[(core,'interim_core','SVI/tract/Parks cleaning intermediates; source inputs and config hashes in data_quality_summary.json. CSV CRS is inferred/provisional. No modeling cohort or candidate acceptance.'),(root/'data/interim/svi_rank_provenance','svi_provenance_evidence','Official CDC New York 2022 extract and comparison evidence; not a replacement of the raw input.'),(root/'data/interim/osm_original_qa','osm_original_qa','Structural QA of the immutable original mixed-date network. Component count is descriptive, not a routing failure.'),(network,'osm_coherent_snapshot','New preferred OSM version: one union response, October 18 database timestamp, GraphML/GIS exports and checksums. Original raw archive preserved.')]
for folder,category,note in groups:
    for p in sorted(folder.rglob('*')):
        if not p.is_file():continue
        path=rel(p)
        source_ref='https://www.openstreetmap.org/copyright' if category=='osm_coherent_snapshot' else 'https://svi.cdc.gov/Documents/Data/2022/csv/states/NewYork.csv' if category=='svi_provenance_evidence' else 'See per-run metadata and immutable raw-file manifest'
        known[path]={'category':category,'repository_path':path,'original_path':'Derived/acquired interim artifact; see per-run provenance record','bytes':str(p.stat().st_size),'sha256':sha(p),'intake_date':'2026-10-18','source_reference':source_ref,'status':'produced_and_verified','notes':note}
with csv_path.open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(known.values())
report=f'''# Feedback implementation report

The feedback was applied across the data pipeline, not only to the pedestrian network. Core cleaning is complete; unresolved research choices apply only to their dependent routing/modeling steps.

## Completed and checked

- All 40 raw-file checksums match the original intake. No raw files were changed or deleted.
- SVI: filtered the 5,394-row statewide file to 2,324 NYC tracts using county FIPS. Converted -999 numeric sentinels to null while retaining original values. Preserved all 11 populated missing-rank tracts (10,895 people), the 82 zero-population tracts, and the supplied valid ranks. No imputation, reranking, or modeling-cohort selection.
- Ranking provenance: the intake file is byte-identical to [CDC's official New York 2022 extract](https://svi.cdc.gov/Documents/Data/2022/csv/states/NewYork.csv). All 5,394 IDs, primary populations and five theme/overall ranks match. [CDC documents that individual-state downloads use within-state rankings](https://svi.cdc.gov/dataDownloads/data-download.html). This verifies New York state ranking interpretation; original download history is still unknown.
- Tracts: preserved all 2,325 geometries and canonical 11-character GEOIDs. The one-to-one left join has 2,324 matches, one geometry-only tract (36085990100), and no SVI-only records. The unmatched tract retains null population/rank, not invented zeros.
- Parks: cleaned attributes and profiled categories for all 2,061 unique GISPROPNUM properties. Kept MAPPED categorical and normalized true/false text with missingness retained. No dissolving, suffix stripping, or candidate filtering.
- Parks geometry: wrote 14 valid make_valid proposals to interim data, with original WKT/hash, validity reasons, part/hole changes and provisional area deltas. None is accepted as candidate geometry. Areas use an explicitly provisional lon/lat-to-EPSG:2263 interpretation; CRS provenance remains unresolved.
- Original OSM structural QA passes, with 3,225 weak/strong components and zero invalid/nonpositive lengths. Components are descriptive QA; actual origin/entrance routing feasibility has not been evaluated.
- New coherent OSM network: one combined walking/shared-path response, source timestamp **{nm['source_timestamp']}**. It contains **{nm['nodes']:,} nodes** and **{nm['directed_edges']:,} directed edges**, with **{nm['weak_components']:,} components** retained. GraphML reload, finite positive lengths, five-borough coverage and all nine crossing-route screens passed. No artificial/ferry links were added. Exact query, source response, metadata, GraphML, GeoPackage and checksums are archived together.
- Independent output checks and a repeat run passed with identical cleaned CSV hashes and semantic results. Source files, original tract geometry strings and all valid supplied SVI ranks remain unchanged.

## Use these outputs

The authoritative paths for this implementation are in `docs/current_artifacts.json`.

- Core intermediates: `{rel(core)}/`
- Preferred coherent network: `{rel(network)}/nyc_walk.graphml`
- Original mixed-date network remains untouched under `data/raw/osm/`; use it for historical provenance, not as the preferred network for new analysis.
- Reusable code: `src/data/clean_core.py`, `verify_core_results.py`, `verify_svi_provenance.py`, `qa_frozen_network.py`, and `refresh_osm.py`.

Earlier attempted-run folders are retained for traceability. The artifact map identifies the successful current versions. Derived data and network files remain ignored by Git.

## Decisions still needed for the relevant next stages

Choose a common model-cohort/missing-rank policy; candidate categories, minimum acreage and joint-site handling; repair acceptance; CSV CRS confirmation; and tract-origin method. Actual park entrance points, entrance linkage/aggregation and snapping rules are required before candidate routing and a cost matrix. Service-area polygons are not entrances. None of these remaining choices prevents the completed cleaning work.

ACS sensitivity and Community District reporting remain deferred. No accessibility matrix or optimization has been run. The reference Word audit was preserved; `docs/implementation_priorities.md` supplies the revised operational priorities. Source/documentation changes are local and have not been committed or pushed in this task.
'''
(root/'docs/feedback_implementation_report.md').write_text(report,encoding='utf-8')
p=root/'README.md';text=p.read_text(encoding='utf-8');a=text.index('## Current status');b=text.index('## Layout')
status=f'''## Current status

Core SVI, tract and Parks cleaning has run and passed independent checks and deterministic repeat-run comparison. All 40 raw files remain unchanged. See docs/feedback_implementation_report.md and docs/current_artifacts.json for the checked results and exact output paths.

SVI ranks are verified as New York state rankings by byte-for-byte comparison with the official CDC extract. All missing-rank and unmatched-tract cases remain preserved. Parks repairs are proposals only, and candidate eligibility and the common modeling cohort remain undecided.

The preferred OSM network now uses one coherent source response dated {nm['source_timestamp']}, with {nm['nodes']:,} nodes and {nm['directed_edges']:,} directed edges. The original mixed-date archive remains unchanged for provenance. Component counts are descriptive QA; feasibility for actual tract origins and candidate entrances is still pending.

The supplied parks_access files are service-area polygons, not entrances. This blocks entrance-based routing, not cleaning. ACS sensitivity and Community District reporting are deferred. No cost matrix or optimization has been run.

'''
text=text[:a]+status+text[b:]
text=text.replace('data/raw/osm/nyc_walk_2026-10-18.graphml',artifacts['preferred_network_graphml'])
text+='''\n## Cleaning and verification\n\n```powershell\npython src/data/clean_core.py --root .\npython src/data/verify_core_results.py --root . --core-dir data/interim/core_66d52f0a53d01ca6\n```\n\nUse docs/implementation_priorities.md for the distinction between ready cleaning work, research decisions, routing dependencies and deferred extensions. Geometry layers under interim are explicitly provisional, not accepted final candidate/demand layers.\n'''
p.write_text(text,encoding='utf-8')
p=root/'docs/decision_log.md';text=p.read_text(encoding='utf-8');heading='## 2026-10-18 — Feedback applied and core preparation executed'
if heading not in text:
    text+='\n'+heading+'\n\n- Replaced global release gating with stage-specific readiness. Missing entrances do not block cleaning; ACS and Community Districts are deferred.\n- Executed and verified SVI/tract/Parks core preparation, preserving the 11 missing-rank populated tracts and the unmatched tract with null population. No cohort/filter/imputation policy was invented.\n- Confirmed the SVI file is byte-identical to the official CDC New York state 2022 extract; state ranking interpretation is verified.\n- Applied the one-GISPROPNUM identity property mapping and emitted 14 unaccepted geometry repair proposals with per-feature diagnostics.\n- Verified original graph topology and retained all components; actual origin/access component feasibility remains pending.\n- Acquired and checked one coherent OSM response dated '+nm['source_timestamp']+'. The new separately frozen interim graph is preferred for future work; the mixed-date raw archive is unchanged.\n- Current paths and detailed evidence are in current_artifacts.json and feedback_implementation_report.md. All 40 raw hashes still match; derived files remain ignored by Git.\n'
p.write_text(text,encoding='utf-8')
p=root/'AGENTS.md';text=p.read_text(encoding='utf-8');text+='\n- Current successful artifacts are listed in docs/current_artifacts.json. Use the separately frozen coherent network there for future work; preserve data/raw/osm as historical intake. SVI ranks have been verified as New York state ranks against a byte-identical official CDC extract.\n';p.write_text(text,encoding='utf-8')
delivery=Path(__file__).resolve().parent.parent/'outputs/feedback_implementation_report.md';delivery.write_text(report,encoding='utf-8')
print(json.dumps({'current_artifacts':artifacts,'raw_files_unchanged':len(originals),'manifest_rows':len(known),'report':str(delivery)},indent=2))
