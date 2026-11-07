"""Archive review evidence and update provenance; never promote proposed assignments."""
from pathlib import Path
import csv,hashlib,importlib.metadata,json,platform,re,shutil,zipfile
import pandas as pd
from approach_a_spatial_qa import sha
OUT=Path('outputs/final_prematrix_review_2026-10-25')
def main():
    summary=json.loads((OUT/'summary.json').read_text());crs=json.loads((OUT/'crs_verification.json').read_text())
    execsummary='''# Final pre-matrix review — executive summary

The October 25 baseline is preserved. **Actual unresolved demand remains 12 tracts / 49,540 residents.** No origin corrections or exclusions have been applied.

The active source-CRS issue is resolved: 20 archived tract/Parks geometries exactly match the official portal samples, whose geometry datatype uses WGS84 longitude/latitude. Existing EPSG:4326 -> EPSG:32618 transformations are appropriate. The unused service-area CSV remains strongly inferred rather than fully verified; it is not a matrix dependency.

The proposed compact-component QA rule flags 14 currently assigned tracts / 41,347 residents overall (7 principal-cohort tracts / 33,812 residents). Six of the 12 exceptions would become reachable under its candidate-independent simulation, covering 27,921 residents. The rule is a review flag, not component deletion; observed small components at several real parks demonstrate false-positive risk.

Two additional individual alternatives are documented at 120.3 m (36061020300) and 94.6 m (36085014606), also chosen without candidate reachability. All eight proposed assignments need project-lead approval. If approved and validated, four cases / 11,576 residents would remain: three have no active in-polygon node within 250 m; one has disconnected golf-course paths and no validated candidate crossing. They require explicit origin/envelope decisions or temporary exclusion with limitations.

The unresolved group is about 0.575% of citywide integrated population, but includes concentrated neighborhoods and SVI ranks from 0.1228 to 0.9626. Its small total share does not make silent exclusion acceptable for an equity comparison. No case is confirmed genuinely physically unreachable.

The matrix can proceed only after the remaining origin/treatment decisions and repeated QA. Under the conditional scenario of eight approved corrections plus four explicitly approved holds, demand would be 2,226 tracts / 8,594,727 residents against 431 candidates. This is not an accepted cohort or a matrix result.

Start with implementation_report.md (12-row disposition table), map_gallery.html (12 complete maps), component_rule_review.md, and csv_crs_provenance.md. The exact approval options are in tables/eight_proposed_node_reassignments_FOR_APPROVAL.csv. No matrix, optimization, commit or push was produced.
'''
    (OUT/'executive_summary.md').write_text(execsummary,encoding='utf-8')
    (OUT/'README.txt').write_text('Open map_gallery.html locally; its images are included in maps/. Reports and tables are self-contained. The local 274 MB review_context.pkl computation cache is omitted from the ZIP; it is reproducible from unchanged repository inputs by implementation/final_prematrix_exceptions.py. No baseline graph or raw dataset is replaced. Run Python scripts from the repository root in this order: final_prematrix_exceptions.py, audit_spatial_csv_crs.py, propose_origin_component_rule.py, render_final_exception_review.py, finish_final_prematrix_review.py, package_final_prematrix_review.py. Official verification evidence is included; check_csv_crs_samples.py is a separate read-only optional network verification step, not a dataset refresh. Existing GIS dependencies are recorded in software_versions.json.\n',encoding='utf-8')
    versions={p:importlib.metadata.version(p) for p in ['pandas','numpy','networkx','shapely','geopandas','pyproj','matplotlib']};versions['python']=platform.python_version()
    (OUT/'software_versions.json').write_text(json.dumps(versions,indent=2))
    docs=Path('docs');log=docs/'decision_log.md';entry='''

## 2026-10-25 — Final focused pre-matrix review of the accepted baseline

The user accepted the October 25 integration pass as the implementation baseline and authorized a focused read-only exception/CRS review. Baseline candidate counts remain 629 attribute-eligible, 431 routable and 198 no-proxy exclusions. All 12 additional unresolved tracts / 49,540 residents remain in the data; no new origin assignments or exclusions were applied.

Source-CRS interpretation is now VERIFIED for the active tract/Parks CSVs using official portal schema/datatype metadata and 20 exact geometry-coordinate sample matches (two per borough per source). EPSG:4326 longitude/latitude export -> EPSG:32618 working coordinates remains unchanged. The missing original acquisition receipt is not recovered; this is CRS verification with retrospective source identification, not full-file byte provenance. The unused service-area CSV remains strongly inferred and does not block current routing. Evidence: outputs/final_prematrix_review_2026-10-25/csv_crs_provenance.md.

A deterministic component QA rule is PROPOSED ONLY: <=2 nodes, or 3–20 nodes with <=400 m footprint diagonal, <=1500 m physical nonloop edge length, no through-street ways, and only local pedestrian/service way types. It flags origins for review, never deletes graph components. It affects 14 assigned origins / 41,347 people overall, including 7 principal-cohort origins / 33,812 people. Six focus cases / 27,921 people have independent hypothetical alternatives that reach candidates afterward. Two larger-component individual alternatives are also documented; all eight / 37,964 people require approval. Four cases / 11,576 people would remain after those hypothetical approvals, requiring explicit treatment. No proposed rule or node is adopted.

Classification: A 3 tracts /5685; B 5/24978; C 2/6876; D 1/5891; F 1/6110. No physical unreachability confirmed; policy effects do not imply access restrictions are incorrect. Matrix remains blocked pending explicit origin/treatment decisions and repeat QA. No optimization, commit or push. Full review: outputs/final_prematrix_review_2026-10-25/implementation_report.md.
'''
    if 'Final focused pre-matrix review of the accepted baseline' not in log.read_text(encoding='utf-8'):
        with log.open('a',encoding='utf-8') as f:f.write(entry)
    art=json.loads((docs/'current_artifacts.json').read_text());art['spatial_acceptance']='14 repairs accepted; active tract/Parks CSV EPSG:4326 export CRS verified by official metadata and exact samples'
    art['final_prematrix_review_2026_10_25']={'directory':OUT.as_posix(),'report':(OUT/'implementation_report.md').as_posix(),'status':'REVIEW_COMPLETE_DECISIONS_REQUIRED','actual_unresolved_tracts':12,'actual_unresolved_population':49540,'active_source_CRS_gate':'RESOLVED','proposal_only':True,'matrix_created':False}
    (docs/'current_artifacts.json').write_text(json.dumps(art,indent=2))
    dec=json.loads((docs/'cleaning_decisions.json').read_text());dec['csv_crs_provenance_verification']={'status':'VERIFIED_ACTIVE_TRACT_PARKS_EXPORT_CRS','date':'2026-10-25','source_crs':'EPSG:4326 X=longitude,Y=latitude','working_crs':'EPSG:32618','official_geometry_samples_exact':20,'evidence':(OUT/'csv_crs_provenance.md').as_posix(),'acquisition_receipt_missing':True,'unused_service_area_csv':'strongly inferred; not used for matrix','coordinates_changed':False}
    dec['origin_component_rule_proposal']={'status':'NOT_APPROVED_NOT_IMPLEMENTED','path':(OUT/'component_rule_proposal.json').as_posix(),'affected_assigned_origins':14,'affected_population':41347,'actual_origin_changes':0}
    (docs/'cleaning_decisions.json').write_text(json.dumps(dec,indent=2))
    agent=Path('AGENTS.md')
    if 'Final pre-matrix review evidence — 2026-10-25' not in agent.read_text(encoding='utf-8'):
        with agent.open('a',encoding='utf-8') as f:f.write('\n\n## Final pre-matrix review evidence — 2026-10-25\n\nThe accepted October 25 baseline is immutable for this review. Active tract/Parks CSV source CRS is now verified as EPSG:4326 geographic export using official metadata and 20 exact sampled geometries; preserve existing EPSG:32618 transformations. See outputs/final_prematrix_review_2026-10-25. All 12 tracts /49,540 residents remain unresolved until approval. The proposed compact-component rule and eight individual node options are proposals only; do not adopt them or exclude the residual cases without approval. No matrix or optimization has been authorized past the outstanding gates.\n')
    rd=Path('README.md')
    if 'Final pre-matrix exception review' not in rd.read_text(encoding='utf-8'):
        with rd.open('a',encoding='utf-8') as f:f.write('\n\n### Final pre-matrix exception review\n\nSee `outputs/final_prematrix_review_2026-10-25/executive_summary.md` and `map_gallery.html`. Source CRS is verified for active tract/Parks CSVs; 12 tracts /49,540 residents remain unresolved pending origin/treatment decisions. Proposed component rules and eight candidate-independent node alternatives have not been applied. No matrix was constructed.\n')
    # Code/provenance copies are small; bulky citywide context cache is excluded from the review archive.
    code=OUT/'implementation';code.mkdir(exist_ok=True)
    for name in ['final_prematrix_exceptions.py','check_csv_crs_samples.py','audit_spatial_csv_crs.py','propose_origin_component_rule.py','render_final_exception_review.py','finish_final_prematrix_review.py','package_final_prematrix_review.py','approach_a_spatial_qa.py']:
        shutil.copy2(Path('src/analysis')/name,code/name)
    v=json.loads((OUT/'validation.json').read_text());v['all_12_maps_visually_checked']=True
    for name,digest in json.loads((OUT/'evidence/accepted_baseline_checksums.json').read_text()).items():assert sha(Path(name))==digest
    protected=pd.read_csv('outputs/midterm_integration_2026-10-25/tables/protected_inputs_verified_after.csv')
    for r in protected.itertuples():assert sha(Path(r.path))==r.sha256
    # Self-contained gallery: verify every referenced image exists.
    for src in re.findall(r'<img src="([^"]+)"',(OUT/'map_gallery.html').read_text(encoding='utf-8')):assert (OUT/src).is_file()
    (OUT/'validation.json').write_text(json.dumps(v,indent=2))
    files=[p for p in sorted(OUT.rglob('*')) if p.is_file() and p.name not in ['review_context.pkl','checksums.json']]
    checks={p.relative_to(OUT).as_posix():sha(p) for p in files};(OUT/'checksums.json').write_text(json.dumps(checks,indent=2));files.append(OUT/'checksums.json')
    archive=OUT.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files:z.write(p,p.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,digest in checks.items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
    digest=sha(archive);archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n')
    manifest=pd.read_csv(docs/'data_manifest.csv',dtype=str).fillna('');new=[]
    for p in files+[archive,archive.with_suffix('.zip.sha256')]:
        new.append({'category':'final_prematrix_exception_review','repository_path':p.as_posix(),'original_path':'','bytes':str(p.stat().st_size),'sha256':sha(p),'intake_date':'2026-10-25','source_reference':'Accepted October 25 baseline; frozen OSM; official portal metadata/sample verification; see evidence and reports','status':'READ_ONLY_BASELINE_REVIEW_PROPOSALS_NOT_ADOPTED','notes':'No source/coordinate/origin changes. All 12 tracts retained; no matrix or optimization.'})
    manifest=manifest.loc[~manifest.repository_path.isin([r['repository_path'] for r in new])]
    pd.concat([manifest,pd.DataFrame(new)],ignore_index=True).to_csv(docs/'data_manifest.csv',index=False,lineterminator='\n')
    print(json.dumps({'archive':archive.as_posix(),'bytes':archive.stat().st_size,'sha256':digest,'files_in_archive':len(files),'baseline_and_raw_unchanged':True},indent=2))
if __name__=='__main__':main()
