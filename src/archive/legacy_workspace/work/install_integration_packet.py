from pathlib import Path
import csv,json,shutil,hashlib
import pandas as pd
work=Path(__file__).resolve().parent
root=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
out=work.parent/'outputs/integration_diagnostics_2026-10-19'
target=root/'outputs/integration_diagnostics_2026-10-19'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
cfg=json.loads((root/'docs/cleaning_decisions.json').read_text(encoding='utf-8'))
assert cfg['candidate_filter'] is None and cfg['park_geometry_repair_acceptance'] is None and cfg['tract_origin_method'] is None and cfg['missing_svi_rank_handling']['final_model_cohort'] is None
current=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));core=root/current['core_directory']
pd.read_csv(core/'parks_geometry_repair_review.csv').to_csv(out/'tables/geometry_repair_source_and_proposal.csv',index=False)
summary=json.loads((out/'diagnostic_summary.json').read_text())
assert summary['policy_status']=='PROPOSED_NOT_APPROVED' and not summary['optimization_started'] and not summary['cost_matrix_created']
sc=pd.read_csv(out/'tables/candidate_scenario_property_records.csv')
assert len(sc)==6183 and sc.groupby('threshold_acres').size().eq(2061).all()
assert not sc.eligibility_approved.any()
sets={v:set(sc.loc[sc.threshold_acres.eq(v)&sc.scenario_status.eq('PROPOSED_PASS'),'park_property_id']) for v in [.5,1,2]}
assert sets[2]<=sets[1]<=sets[.5]
assert [len(sets[x]) for x in [.5,1,2]]==[811,623,344]
repairs=pd.read_csv(out/'tables/park_geometry_review_DECISIONS_PENDING.csv')
assert len(repairs)==14 and repairs.review_decision.eq('PENDING').all() and repairs.symmetric_difference_m2.isna().all()
assert len(list((out/'maps/geometry_repairs').glob('*.png')))==14
with (root/'docs/data_manifest.csv').open(encoding='utf-8',newline='') as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
originals=[r for r in rows if r['repository_path'].startswith('data/raw/')]
for r in originals:assert sha(root/r['repository_path'])==r['sha256']
assert len(originals)==40
tests={'status':'PASS','raw_files_unchanged':40,'properties_per_scenario':2061,'scenario_records':6183,'threshold_sets_nested':True,'draft_pass_counts':[811,623,344],'repair_decisions_pending':14,'invalid_original_overlay_area_recorded_as_undefined':True,'repair_panels':14,'project_policy_nulls_preserved':True,'external_lookup_override_test':json.loads((out/'configuration_override_test.json').read_text())}
(out/'validation_results.json').write_text(json.dumps(tests,indent=2),encoding='utf-8')
# Preserve executed generator code and the small support programs with the packet.
code=out/'code';code.mkdir(exist_ok=True)
for source,name in [('integration_diagnostics.py','integration_diagnostics.py'),('render_origin_review.py','render_origin_review.py'),('write_integration_review.py','build_review_packet.py')]:
    shutil.copy2(work/source,code/name)
    destination=root/'src/analysis'/name
    if destination.exists() and sha(destination)!=sha(work/source):raise FileExistsError('Refusing to overwrite existing analysis program: '+str(destination))
    shutil.copy2(work/source,destination)
optional=root/'requirements-diagnostics.txt'
if not optional.exists():optional.write_text('-r requirements.txt\nmatplotlib==3.9.2\nreportlab==4.4.9\n',encoding='utf-8')
draft=root/'docs/candidate_screen_proposal_2026-10-19'
draft.mkdir(exist_ok=True)
for p in (out/'configuration').iterdir():
    q=draft/p.name
    if q.exists() and sha(q)!=sha(p):raise FileExistsError('Refusing to overwrite a revised project draft: '+str(q))
    shutil.copy2(p,q)
checks={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='packet_checksums.json'}
(out/'packet_checksums.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
if target.exists():raise FileExistsError('Refusing to overwrite existing diagnostic output directory: '+str(target))
shutil.copytree(out,target)
for name,digest in checks.items():assert sha(target/name)==digest,name
current['integration_diagnostics_2026_10_19']={'report':'outputs/integration_diagnostics_2026-10-19/integration_review.md','decision_register':'outputs/integration_diagnostics_2026-10-19/one_page_decision_register.pdf','map_gallery':'outputs/integration_diagnostics_2026-10-19/map_gallery.html','configuration':'docs/candidate_screen_proposal_2026-10-19','status':'PROPOSED_NOT_APPROVED','origin_components_in_proposed_common_cohort':32,'final_policy_unchanged':True}
(root/'docs/current_artifacts.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
heading='## 2026-10-19 — Remaining integration diagnostics and proposal check'
p=root/'docs/decision_log.md';text=p.read_text(encoding='utf-8')
if heading not in text:text+='\n'+heading+'\n\n- Reused completed cleaning and the coherent frozen graph. Read the supplied DATA698_Proposal.docx directly; preserved it and all 40 raw inputs.\n- Produced observed inventories, draft category/subtype/jurisdiction lookups, 0.5/1/2 total-property-acre scenarios, property samples, maps, tract-origin experiments and 14 pending geometry-review panels.\n- Draft proposed-pass counts are 811/623/344; these are not approved candidates. Triangle/Plaza remains combined and in review.\n- Attribute-only proposed principal cohort is 2,231 tracts / 8,611,572 people. Missing-rank and unmatched records remain integrated; no final cohort is approved.\n- Diagnostic nearest-node snaps place that cohort on 32 graph components; 30 of its tracts snap to components smaller than 1,000 nodes. Do not freeze the origin or p grid before access/component review.\n- Classified an OSM access proxy as an unspecified measurement extension requiring explicit approval, not an already-authorized method. No matrix, optimization, proxy source acquisition or final policy approval occurred.\n- See outputs/integration_diagnostics_2026-10-19/integration_review.md and current_artifacts.json. Validated editable lookup behavior, nested scenario sets, pending repairs, and unchanged raw hashes.\n'
p.write_text(text,encoding='utf-8')
p=root/'README.md';text=p.read_text(encoding='utf-8')
if '## October 19 integration diagnostics' not in text:text+='\n## October 19 integration diagnostics\n\nSee [the evidence-backed integration review](outputs/integration_diagnostics_2026-10-19/integration_review.md) and [one-page decision register](outputs/integration_diagnostics_2026-10-19/one_page_decision_register.pdf). The packet includes proposed lookup configuration, threshold tests, maps and pending repair decisions. These are diagnostics, not accepted candidates or origins. Install requirements-diagnostics.txt to rerun the optional map/report programs. Core cleaning outputs and all raw files are unchanged.\n'
p.write_text(text,encoding='utf-8')
known={r['repository_path']:r for r in rows}
for p in target.rglob('*'):
    if p.is_file():
        rel=p.relative_to(root).as_posix();known[rel]={'category':'integration_diagnostic_PROPOSED','repository_path':rel,'original_path':'Derived from prepared core and frozen network; see diagnostic_summary.json','bytes':str(p.stat().st_size),'sha256':sha(p),'intake_date':'2026-10-19','source_reference':'Supplied proposal and prepared-source hashes in packet','status':'diagnostic_verified_not_approved','notes':'No final eligibility/cohort/origin/repair decision; no optimization or cost matrix. Inputs unchanged.'}
with (root/'docs/data_manifest.csv').open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(known.values())
zip_path=shutil.make_archive(str(out),'zip',root_dir=out.parent,base_dir=out.name)
print(json.dumps({'packet_directory':str(target),'files_checksum_verified':len(checks),'zip':zip_path,'zip_bytes':Path(zip_path).stat().st_size,'validation':tests},indent=2))
