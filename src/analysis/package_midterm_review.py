"""Record approvals/results and package the provisional midterm integration review."""
from pathlib import Path
import csv,gzip,hashlib,json,shutil,zipfile,xml.etree.ElementTree as ET
import pandas as pd
from approach_a_spatial_qa import sha

def main(root=Path('.')):
    rel='outputs/midterm_integration_2026-10-25';out=root/rel
    art=json.loads((root/'docs/current_artifacts.json').read_text())
    summary=json.loads((out/'summary.json').read_text());config=json.loads((out/'approved_configuration.json').read_text())
    config['primary_routing_policy']={'hard_exclude_foot':['no','private'],'hard_exclude_general_access_without_same_source_foot_override':['no','private'],'pedestrian_overrides':['yes','designated','permissive'],'locked_barriers':'exclude','keep_flag_general_access':['customers','destination'],'keep_flag':'conditional without unconditional prohibition; gate without explicit prohibition/not tagged locked','manual_hold_foot':'customers,destination,permit,other unrecognized pedestrian-specific values','unclassified_general_access':'manual hold','directional_foot_tags':'manual hold','different_source_way_override':'never'}
    config['demand_cohort']={'missing_rank':'exclude from both principal models; retain rows; 10895 residents','unmatched_36085990100':'retain; ineligible; no imputation','sea_gate_36047033600':'retain; temporary matrix exclusion; 5269 residents','additional_unreachable':'material QA block, not automatically excluded'}
    config['category_mapping_reference']='tables/applied_category_jurisdiction_lookup.csv'
    config['candidate_access']='multiple computationally validated pedestrian edge-boundary crossings only; no crossing means not routable; not official entrances'
    (out/'approved_configuration.json').write_text(json.dumps(config,indent=2))
    shutil.copy2(out/'approved_configuration.json',root/'docs/midterm_spatial_configuration_2026-10-25.json')
    shutil.copy2(Path(r'C:\Users\rahar\.codex\attachments\3da39da9-a579-4191-84e6-0feed49b927e\Pasted text.txt'),out/'project_lead_approval.txt')
    repairs=out/'maps/accepted_geometry_repairs';repairs.mkdir(exist_ok=True)
    for file in (root/'outputs/focused_reachability_review_2026-10-19/maps/geometry_repairs').glob('*.png'):shutil.copy2(file,repairs/file.name)
    gallery=(out/'map_gallery.html').read_text(encoding='utf-8').split('<h2>Accepted geometry repair review evidence')[0].replace('</html>','')+'<h2>Accepted geometry repair review evidence</h2><p>Exact prior review maps; project-lead acceptance recorded October 25.</p>'
    for file in sorted(repairs.glob('*.png')):gallery+=f'<h3>{file.stem}</h3><img src="maps/accepted_geometry_repairs/{file.name}">'
    (out/'map_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    shutil.copy2(out/'tables/pre_matrix_quality_summary.csv',out/'data_quality_summary.csv')
    origin=pd.read_csv(out/'tables/integrated_tract_origin_and_cohort_audit.csv',dtype={'GEOID':str});unresolved=pd.read_csv(out/'tables/material_unresolved_principal_demand.csv',dtype={'GEOID':str})
    # Independent graph serialization count check.
    counts={'node':0,'edge':0}
    with gzip.open(out/'routing_view/primary_walk.graphml.gz','rb') as f:
        for event,el in ET.iterparse(f,events=['end']):
            name=el.tag.split('}')[-1]
            if name in counts:counts[name]+=1;el.clear()
    assert counts=={'node':355750,'edge':summary['primary_directed_arcs']}
    pol=pd.read_csv(out/'tables/directed_arc_restriction_adjudication.csv');priv=pol.loc[pol.exact_simplified_foot_private]
    assert len(priv)==498 and priv.derived_state.eq('EXCLUDE').all()
    validation=json.loads((out/'validation.json').read_text());validation.update(graphml_roundtrip_counts=counts,all_498_foot_private_arcs_excluded=True,map_contact_sheet_visually_checked=True,accepted_repair_maps=len(list(repairs.glob('*.png'))),matrix_refusal_executed=True)
    assert validation['accepted_repair_maps']==14
    (out/'validation.json').write_text(json.dumps(validation,indent=2))
    report=(out/'implementation_report.md').read_text(encoding='utf-8')
    # The JSON is an explicit count table, not prose.
    if '```json' not in report:
        start=report.index('{');end=report.index('\n}',start)+2
        report=report[:start]+'```json\n'+report[start:end]+'\n```'+report[end:]
    report=report.split('\n## Scope of origin approval')[0]
    report+='\n## Scope of origin approval\n\nThe largest-component point-on-surface, candidate independence, same-polygon containment and 250 m envelope are approved. The memo leaves “trivial/isolated local component” unquantified. A minimum structural >2-node rule was used for this diagnostic run; it does not satisfy all remaining cases. The >10/>50/>100 alternatives are evidence for deciding this refinement, not approved corrections. No final origin table is promoted.\n'
    (out/'implementation_report.md').write_text(report,encoding='utf-8')
    executive=f'''# Midterm integration result — October 25, 2026

**Matrix held at the required QA gate.** The approved configuration is implemented provisionally, with the remaining origin-definition ambiguity documented.

- Primary view: 1,088,860 directed arcs; source and conservative view unchanged.
- All 14 approved Parks repairs applied in a new analysis field; original geometry retained.
- 629 attribute-eligible >=1-acre properties; 198 without validated crossings; **431 routable candidates**, represented by 4,224 crossing proxies.
- Borough candidate counts: Bronx 73; Brooklyn 121; Manhattan 73; Queens 124; Staten Island 40.
- 2,218 principal-cohort tracts / 8,556,763 residents currently have assigned, in-polygon origins and at least one finite candidate route. This is a diagnostic count, not an approved reduced cohort.
- **12 additional tracts / 49,540 residents remain unresolved:** three / 5,685 lack an acceptable node within the approved envelope; nine / 43,855 have an assigned node but no reachable screened candidate.
- Approved exclusions remain separate: missing SVI rank, 11 tracts / 10,895 residents; Sea Gate, 5,269 residents; unmatched 36085990100 has no imputed population. Zero-population rows are preserved.

Before matrix construction: resolve the 12 tract exceptions; settle the structural meaning of trivial/isolated origin components using the independent alternatives; establish the source CSV CRS or explicitly accept the documented EPSG:4326 interpretation. No residents have been silently removed. No matrix, p-median, commit or push was produced.

Start with `implementation_report.md`, `data_quality_summary.csv`, and `map_gallery.html`. Every unresolved tract has an individual map. `tables/common_cohort_population_accounting.csv` preserves complete accounting. The matrix job refuses non-PASS gates and has been tested for directed boundary-offset costs.
'''
    (out/'executive_summary.md').write_text(executive,encoding='utf-8')
    docs=root/'docs';log=docs/'decision_log.md'
    entry='''

## 2026-10-25 — Approved midterm spatial integration implemented; matrix gate held

Authority: project-lead APPROVED attachment plus Planning GPT configuration supplied by the user. This supersedes prior pending decisions for the primary >=1 total-property-acre screen (0.5/2 sensitivity), allowed/review/excluded categories, joint DPR flags, all 14 named repairs, the common SVI population cohort, and primary vs conservative routing policy. Frozen source and raw files remain unchanged. Configuration: docs/midterm_spatial_configuration_2026-10-25.json.

Proposal commitments: shortest pedestrian-network distance in meters, one GISPROPNUM per property, population vs vulnerability-sensitive comparison. Implementation refinements: source-way-specific permission precedence, retained/flagged conditional and gate access, same-edge crossing offsets, candidate-independent largest-part origins within 250 m, retained original geometry/origin records. Midterm limitations: computational proxies are not official entrances; CSV source CRS remains inferred; trivial/isolated origin component definition remains unquantified in the approval.

Results: 629 attribute-eligible properties, 198 without validated proxies, 431 routable candidates / 4,224 proxies. Primary 1,088,860 arcs / 5,780 weak components. All 14 repairs adopted in new analysis fields. 2,218 tracts / 8,556,763 people currently assigned and reachable; NOT an approved reduced cohort. Beyond Sea Gate, 12 principal-cohort tracts / 49,540 people remain blocked (3 origin manual review; 9 no reachable screened candidate). The 11 missing-rank tracts / 10,895 people are excluded from both models as approved; unmatched 36085990100 preserved without imputation; Sea Gate / 5,269 people explicitly held. All 2,325 integrated rows retained.

Decision gate: no matrix until the additional tract failures, numerical/structural origin acceptability and CSV CRS provenance/assumption are resolved. No candidate-aware origin rule adopted. Conservative graph retained for sensitivity; optimization remains deferred and was not run. Full evidence: outputs/midterm_integration_2026-10-25/implementation_report.md. No commit or push.
'''
    if '## 2026-10-25 — Approved midterm spatial integration implemented' not in log.read_text(encoding='utf-8'):
        with log.open('a',encoding='utf-8') as f:f.write(entry)
    if '## Midterm implementation authorization — 2026-10-25' not in (root/'AGENTS.md').read_text(encoding='utf-8'):
      with (root/'AGENTS.md').open('a',encoding='utf-8') as f:f.write('''

## Midterm implementation authorization — 2026-10-25

User approved the midterm configuration in docs/midterm_spatial_configuration_2026-10-25.json, superseding the earlier unapproved candidate/cohort/repair/primary-policy gates. Primary routing retains specified flagged access; conservative routing is sensitivity only. Fourteen named repairs are accepted in new analysis geometry; preserve originals. Common cohort excludes missing ranks in both models, preserves unmatched tract and Sea Gate with explicit reasons. Candidate-independent origins must remain inside the largest tract polygon and within 250 m. Unquantified trivial/isolated-component handling and additional failures remain explicit QA gates. Current integration outputs are provisional: 12 additional tracts / 49,540 people block matrix construction. Never silently discard them, select origin nodes by candidate reachability, or run optimization. Reuse outputs/midterm_integration_2026-10-25 and its scripts; preserve raw/frozen inputs.
''')
    dec=json.loads((docs/'cleaning_decisions.json').read_text())
    dec.update(candidate_filter={'status':'APPROVED','primary_total_property_acres':1,'sensitivity_acres':[.5,2],'configuration':'docs/midterm_spatial_configuration_2026-10-25.json'},park_geometry_repair_acceptance={'status':'APPROVED','properties':config['repairs_accepted']},tract_origin_method={'status':'APPROVED_CORE_RULE_WITH_COMPONENT_DEFINITION_REFINEMENT_PENDING','method':config['origin_rule']},snap_thresholds={'max_pos_to_node_m':250},multiple_entrance_aggregation_rule='minimum directed shortest-network distance across validated property proxies',network_permission_and_foot_override_rule=config['primary_routing_policy'],access_proxy_acceptance='approved computational crossing QA; not official entrances',unreachable_demand_modeling_rule='Sea Gate explicit temporary exclusion; additional failures BLOCK matrix; no silent exclusions')
    dec['missing_svi_rank_handling']['final_model_cohort']='exclude missing rank from BOTH principal models; retain integrated rows; report 10895 residents'
    dec['candidate_entrance_source']['candidate_eligibility_approved']=True
    dec['candidate_entrance_source']['status']='approved midterm provisional OSM crossing methodology'
    (docs/'cleaning_decisions.json').write_text(json.dumps(dec,indent=2))
    art.update(spatial_acceptance='14 repairs accepted; source CSV CRS unresolved',routing_readiness='approved primary view implemented; 12 additional principal-demand origin/reachability failures block matrix',modeling_readiness='BLOCKED_BEFORE_MATRIX')
    art['midterm_integration_2026_10_25']={'directory':rel,'report':rel+'/implementation_report.md','summary':rel+'/summary.json','configuration':'docs/midterm_spatial_configuration_2026-10-25.json','status':'BLOCKED_BEFORE_MATRIX','matrix_created':False,'routable_candidates':431,'additional_unresolved_tracts':12,'additional_unresolved_population':49540}
    (docs/'current_artifacts.json').write_text(json.dumps(art,indent=2))
    if '### Midterm integration — October 25' not in (root/'README.md').read_text(encoding='utf-8'):
      with (root/'README.md').open('a',encoding='utf-8') as f:f.write('\n\n### Midterm integration — October 25\n\nApproved rules are implemented in `outputs/midterm_integration_2026-10-25/`. Start with `executive_summary.md` and `map_gallery.html`. There are 431 routable candidate properties, but 12 additional principal-cohort tracts (49,540 residents) still fail origin/reachability QA. Source-CSV CRS and the structural origin-component refinement also remain unresolved. No matrix or optimization was produced; all integrated tracts and frozen inputs are preserved.\n')
    # Include reproducible source code in the packet, not raw input data.
    code=out/'implementation';code.mkdir(exist_ok=True)
    for name in ['build_midterm.py','midterm_integration.py','midterm_crossings.py','midterm_matrix.py','finalize_midterm_review.py','package_midterm_review.py','approach_a_spatial_qa.py']:
        shutil.copy2(root/'src/analysis'/name,code/name)
    checks={f.relative_to(out).as_posix():sha(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='checksums.json'}
    (out/'checksums.json').write_text(json.dumps(checks,indent=2))
    zip_path=root/'outputs/midterm_integration_2026-10-25.zip'
    with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(out.rglob('*')):
            if file.is_file():z.write(file,file.relative_to(out).as_posix())
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
        for name,digest in checks.items():assert hashlib.sha256(z.read(name)).hexdigest()==digest
    (root/'outputs/midterm_integration_2026-10-25.zip.sha256').write_text(sha(zip_path)+'  '+zip_path.name+'\n')
    manifest=pd.read_csv(docs/'data_manifest.csv',dtype=str).fillna('')
    paths=[f for f in out.rglob('*') if f.is_file()]+[zip_path,root/'outputs/midterm_integration_2026-10-25.zip.sha256']
    new=[]
    for f in paths:
        rp=f.relative_to(root).as_posix()
        new.append({'category':'midterm_spatial_integration','repository_path':rp,'original_path':'','bytes':str(f.stat().st_size),'sha256':sha(f),'intake_date':'2026-10-25','source_reference':'Existing core + frozen 2026-10-18 graph; project-lead approval in packet','status':'PROVISIONAL_QA_MATRIX_BLOCKED','notes':'Derived integration/evidence; raw unchanged; no optimization; see implementation report'})
    manifest=manifest.loc[~manifest.repository_path.isin([x['repository_path'] for x in new])]
    pd.concat([manifest,pd.DataFrame(new)],ignore_index=True).to_csv(docs/'data_manifest.csv',index=False,lineterminator='\n')
    print(json.dumps({'zip':str(zip_path),'bytes':zip_path.stat().st_size,'sha256':sha(zip_path),'files':len(checks)+1,'validation':validation},indent=2))
if __name__=='__main__':main()
