"""Package focused findings; leave the accepted baseline and proposed nodes unchanged."""
from pathlib import Path
import ast,hashlib,json,pickle,shutil,zipfile,re
import pandas as pd,numpy as np,shapely
from pyproj import Transformer
from approach_a_spatial_qa import sha
OUT=Path('outputs/final_prematrix_review_2026-10-25')
def mdtable(df):
    cols=list(df.columns);return '| '+' | '.join(cols)+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/') for v in row)+' |' for row in df.itertuples(index=False,name=None))+'\n'
def main():
    with (OUT/'evidence/review_context.pkl').open('rb') as f:c=pickle.load(f)
    result=pd.read_csv(OUT/'tables/final_12_case_register.csv',dtype={'GEOID':str})
    trans=Transformer.from_crs(32618,4326,always_xy=True)
    result['conceptual_longitude'],result['conceptual_latitude']=trans.transform(result.conceptual_x_32618,result.conceptual_y_32618)
    result['attempt_longitude'],result['attempt_latitude']=trans.transform(result.attempt_x_32618,result.attempt_y_32618)
    for col in ['selected_node','original_nearest_node','selected_or_attempt_node','primary_component_id','frozen_component_id','proposal_node','nearest_baseline_acceptable_node_in_largest_polygon']:result[col]=result[col].astype('Int64')
    result=result.rename(columns={'deleted_connecting_edges':'component_wide_deleted_connecting_edges'})
    result.to_csv(OUT/'tables/final_12_case_register.csv',index=False)
    rule=json.loads((OUT/'component_rule_proposal.json').read_text());rs=rule['summary'];stats=pd.read_csv(OUT/'tables/proposed_component_rule_all_components.csv').set_index('component_id');cp=c['cp'].copy();cp['component_id']=cp.anchor_u.map(c['cm'])
    examples=cp.loc[cp.component_id.isin(stats.loc[stats.proposed_review_flag].index)].drop_duplicates(['component_id','park_property_id'])[['park_property_id','component_id']].merge(c['pg'][['park_property_id','display_name']],on='park_property_id').merge(stats[['nodes','bbox_diagonal_m','physical_nonloop_length_m','explicit_foot_designation_edges']].reset_index(),on='component_id')
    examples['interpretation']='Potential false positive: component supports an already validated candidate crossing; not automatically a bad network component. No field-validation claim.'
    examples.to_csv(OUT/'tables/observed_legitimate_component_cautions.csv',index=False)
    # Preserve scoped source-tag evidence; omit the entire city network from a 12-case packet.
    nodes=c['nodes'];edges=c['edges'];focuseids=set();outside=[];ntree=shapely.STRtree(nodes.geometry.to_numpy())
    for r in result.itertuples():
        pos=shapely.Point(r.conceptual_x_32618,r.conceptual_y_32618)
        ee=edges.loc[edges.component_id.eq(r.primary_component_id)&edges.retained]
        if r.primary_component_size>1000:ee=ee.loc[ee.geometry.intersects(pos.buffer(750))]
        for s in ee.osmid:
            focuseids.update(int(w) for w in (ast.literal_eval(str(s)) if str(s).startswith('[') else [int(s)]))
        poly=c['tg'].loc[r.GEOID].geometry;big=max(poly.geoms,key=lambda g:g.area) if poly.geom_type=='MultiPolygon' else poly
        ins=nodes.iloc[ntree.query(big,predicate='covers')].copy();ins['distance_m']=ins.geometry.distance(pos)
        ins=ins.loc[ins.acceptable_baseline&ins.component_id.ne(r.primary_component_id)].sort_values(['distance_m','osmid'])
        if len(ins):
            n=ins.iloc[0];outside.append({'GEOID':r.GEOID,'rule':'nearest baseline-acceptable node outside current/attempt component, inside same largest polygon; no reachability criterion','node':int(n.osmid),'distance_m':n.distance_m,'within_250m':n.distance_m<=250,'component_id':int(n.component_id),'component_size':int(n.component_nodes),'post_selection_reaches_candidate':int(n.osmid) in c['reach'],'adopted':False})
    pd.DataFrame(outside).to_csv(OUT/'tables/nearest_other_component_DIAGNOSTIC_ONLY.csv',index=False)
    sim=pd.read_csv(OUT/'tables/proposed_rule_12_exception_simulation.csv',dtype={'GEOID':str,'proposed_node_DIAGNOSTIC_ONLY':'Int64'})
    proposed=[]
    for rr in sim.loc[sim.post_selection_reaches_candidate].itertuples():
        proposed.append({'GEOID':rr.GEOID,'proposed_node':int(rr.proposed_node_DIAGNOSTIC_ONLY),'pos_distance_m':rr.proposed_pos_distance_m,'basis':'nearest acceptable unflagged-component node under proposed compact rule; candidate-independent','requires_approval':True,'applied':False})
    for rr in outside:
        if rr['GEOID'] in ['36061020300','36085014606']:
            assert rr['within_250m'] and rr['post_selection_reaches_candidate']
            proposed.append({'GEOID':rr['GEOID'],'proposed_node':rr['node'],'pos_distance_m':rr['distance_m'],'basis':'individual review: nearest acceptable node outside present component, inside same polygon; candidate-independent','requires_approval':True,'applied':False})
    proposed=pd.DataFrame(proposed).merge(result[['GEOID','borough','E_TOTPOP','RPL_THEMES','selected_node']],on='GEOID')
    assert len(proposed)==8 and proposed.E_TOTPOP.sum()==37964
    proposed.to_csv(OUT/'tables/eight_proposed_node_reassignments_FOR_APPROVAL.csv',index=False)
    residual=result.loc[~result.GEOID.isin(proposed.GEOID)]
    assert len(residual)==4 and residual.E_TOTPOP.sum()==11576
    residual.to_csv(OUT/'tables/four_cases_remaining_after_eight_HYPOTHETICAL_approvals.csv',index=False)
    pd.DataFrame([{'osm_way_id':w,'source_tags':json.dumps(c['ways'][w],sort_keys=True)} for w in sorted(focuseids)]).to_csv(OUT/'tables/exception_component_source_way_tags.csv',index=False)
    # Count accounting includes all 12. Proposed temporary exclusions have not happened.
    total=int(c['o'].E_TOTPOP.sum());principal=int(c['o'].loc[c['o'].principal_cohort_by_population_svi,'E_TOTPOP'].sum())
    unresolved=int(result.E_TOTPOP.sum());assert unresolved==49540 and len(result)==12
    classcounts=result.groupby('cause_class').agg(tracts=('GEOID','size'),population=('E_TOTPOP','sum')).reset_index()
    classcounts.to_csv(OUT/'tables/cause_summary.csv',index=False)
    statsimpact={'all_integrated_population':total,'principal_valid_population_svi_before_geographic_holds':principal,'unresolved_population':unresolved,'unresolved_share_of_integrated_population_pct':100*unresolved/total,'unresolved_share_of_principal_cohort_pct':100*unresolved/principal,'unresolved_min_RPL_THEMES':float(result.RPL_THEMES.min()),'unresolved_max_RPL_THEMES':float(result.RPL_THEMES.max()),'unresolved_population_weighted_RPL_THEMES':float(np.average(result.RPL_THEMES,weights=result.E_TOTPOP))}
    (OUT/'population_materiality.json').write_text(json.dumps(statsimpact,indent=2))
    readiness=result[['GEOID','borough','E_TOTPOP','cause_class','recommendation']].copy();readiness['E_TOTPOP']=readiness.E_TOTPOP.astype(int)
    ruletext=f'''# Proposed trivial/isolated origin-component QA rule

**PROPOSED ONLY. No origins or graph components changed.** Component IDs are the minimum existing OSM node ID within a weak component of the accepted primary view. Sizes count every retained graph node, including zero-degree nodes. Components alone do not determine access suitability.

Flag a component for origin review if either:

1. It has <=2 nodes; or
2. It has 3–20 nodes, a projected bounding-box diagonal <=400 m, a sum of retained physical non-self-loop edge lengths <=1,500 m, no through-street way, and all constituent way highways are footway/path/steps/pedestrian/cycleway/service. Through-street means residential, living_street, unclassified, tertiary, secondary, primary, trunk, road, or the corresponding link values listed in the configuration. Source tags are evaluated per original way. Distinct parallel physical ways count separately; reverse arcs count once.

These are transparent **research/implementation thresholds, not an OSM standard or proven optimal cutoffs**. The observed 3–20-node exception fragments span about 35–355 m and 52–1,024 m of physical linework. Bounds of 400 m/1,500 m capture that compact footprint without rejecting the 76-node street system solely for its size. The existing >2/>10/>50/>100 diagnostics and the full component distribution remain available for sensitivity review.

The flag is a QA queue, **not automatic component deletion or automatic proof an origin is wrong**. If approved after checking the exceptions, simulate relocation to the nearest currently acceptable node on an unflagged component inside the same largest tract polygon and <=250 m from its conceptual point. Break equal-distance ties by OSM node ID. Do not widen the envelope, add a connector, use candidate reachability in selection, or require the largest citywide component. The candidate reachability columns are computed only after the rule selects nodes.

For a private/no-access cut, potential legitimate local path, or island/local settlement, require case review rather than automatic relocation. Explicit indoor/level-step safeguards are retained. An unresolved tract continues to block the matrix unless its documented treatment is approved.

## Observed impact

- {rs['flagged_components']:,} of 5,780 primary components are flagged: {rs['trivial_components']:,} have <=2 nodes (many are retained isolated archive nodes), and {rs['compact_local_components']} meet the compact-local rule. This is **not a graph failure count**.
- Among currently assigned origins: **{rs['affected_assigned_tracts_all']} tracts / {rs['affected_population_all']:,} residents**; {rs['affected_assigned_populated_tracts']} are populated. Within the principal population/SVI cohort: **{rs['affected_principal_cohort_tracts']} tracts / {rs['affected_principal_cohort_population']:,} residents**.
- Seven of the 12 exceptions have assigned origins flagged. Under the candidate-independent simulation, **six / {rs['focus_12_hypothetically_reachable_population']:,} residents** have a finite route afterward. The seventh, Douglaston, still selects a disconnected local component. **{rs['focus_12_still_unresolved_population']:,} residents remain unresolved in this hypothetical scenario.** Actual unresolved population stays 49,540.
- No currently reachable assigned origin is flagged in this dataset. That does not establish zero false-positive risk.

## Positive evidence and failure risks

Strong fragment examples: 36047009002 has four nodes, steps/footways, 51.5 m line length and 34.9 m footprint; 36005009600 has four parking-aisle nodes and 99.0 m line length. These are plausible non-representative tract origins, not proven geometry errors. Public alternative nodes were selected without candidate data.

The rule also flags designated paths in **Q411 Douglaston Park Golf Course**, which may be legitimate local paths despite being poor representatives for a tract-wide public-access model. Do not infer they are erroneous. Six flagged components already support validated candidate proxies, including **Bryant Park, Kissena Corridor Park, Randall's/Wards Island, Asser Levy Park and Forest Park**. This is direct evidence against deleting all flagged components. See `tables/observed_legitimate_component_cautions.csv`.

Conversely, the 76-node Amboy Road component and 180-node institutional component are not compact-fragment flags; they still fail reachability. A blanket >100-node rule would remove the former despite substantive street geometry. The proposed rule is deliberately incomplete as a universal disconnect fix: the directed reachability gate remains required.
'''
    (OUT/'component_rule_review.md').write_text(ruletext,encoding='utf-8')
    report=f'''# Final focused pre-matrix exception review — October 25, 2026

**The accepted baseline is preserved. No matrix is ready yet.** The active tract/Parks CSV CRS gate is resolved, but none of the 12 tract-origin/reachability cases has a correction that is unambiguously covered by the existing approved rule. Therefore **49,540 residents remain unresolved**; no tract has been removed or relabeled physically unreachable.

## Tract recommendations

{mdtable(readiness)}

A=origin representation; B=compact/internal component artifact; C=restriction-policy effect; D=candidate-access coverage gap; E=genuine geographic/network separation; F=unresolved/other. These are evidence-supported working classifications. C does not mean the approved access policy is erroneous. No case is asserted to be genuinely physically unreachable, and no case is assigned E on proximity/topology alone. A recommendation to temporarily exclude is **for project-lead approval, not an applied exclusion**.

Each row's full SVI rank, conceptual and network coordinates, node IDs, component IDs/sizes, distances, reasons and attempted alternatives is in `tables/final_12_case_register.csv` and `tables/origin_attempted_nodes.csv`. `tables/nearest_routable_properties.csv` supplies three named nearby candidates and distances to their property geometry and validated proxies. Those are geometric proximity diagnostics, not route costs. The three unassigned tracts may have a routable old/attempt node, but it is outside the approved envelope or is disallowed: no approved origin exists from which to report a finite model cost.

## Findings that matter for the next decision

- Five cases are compact/internal representation problems (B); Bronx 36005026601 is a separate restriction-cut case that also meets the proposed compact rule. Six candidate-independent hypothetical changes together cover 27,921 residents. These are not installed; the proposed component rule and the private-access case require review.
- Three cases have **zero active primary nodes in the same largest polygon within 250 m**. The nearest baseline-acceptable nodes are 449.2 m (36081066401), 384.7 m (36047016400), and 337.9 m (36085029102). Increasing the envelope or excluding these residents requires explicit approval. Brooklyn's old node also has an explicit private-access restriction.
- Douglaston 36081152901 (5,891 residents) sits on mapped designated paths inside Q411, a Managed Sites property under category review. Its component has no validated boundary crossing; neither candidate eligibility changes nor a fabricated entrance are justified by this review. The compact rule does not resolve its accessibility.
- Manhattan 36061020300 (3,933 residents) loses connection through 13 physical edges carrying no/private access restrictions. Removing these prohibitions is not an approved fix. Its 180-node institutional network also demonstrates why a tiny-component rule cannot settle every origin.
- Staten Island 36085014606 (6,110 residents) lies on a substantive 76-node street/service component containing Amboy Road and 6.62 km of physical linework. It is disconnected already in the frozen source. Near nodes in other components do not prove missing valid links. An independent through-street-incident diagnostic chooses a node 124.9 m from the conceptual origin and reaches candidates, but that is a different origin rule and is not adopted.

## Proposed component rule and impact

The numeric/structural rule and safeguards are in `component_rule_review.md` and `component_rule_proposal.json`. It flags 14 assigned tracts / 41,347 residents across the integrated population; 7 tracts / 33,812 residents in the principal SVI/population cohort. The rule uses graph geometry, size and way semantics only. The hypothetical six resolved exceptions leave 21,619 residents unresolved, but **actual unresolved population remains 49,540 until approval and QA**. Potential false positives are documented with actual proxy-bearing small components; none is deleted.

## Source CRS resolution

Official metadata identifies the tract and Parks columns as Socrata MultiPolygon geographic exports. All **20 sampled archived geometries** (two per borough per input) match official coordinates exactly. Socrata's documented geometry contract is WGS84 longitude/latitude. Thus the existing **EPSG:4326 -> EPSG:32618** transformation is verified for these active inputs. The tract geodatabase's EPSG:2263 metadata describes a different representation; it must not be assigned to the CSV longitude/latitude values. No coordinates were shifted or retransformed.

This verifies CRS interpretation using retrospective official source identification; it does not prove whole-file byte identity or recover a missing download receipt. The unused service-area CSV remains strongly inferred, not fully verified, and does not block this matrix. SVI has no coordinates. See `csv_crs_provenance.md`, its linked official documentation, the complete detected CSV coordinate inventory and sample comparison table.

## Materiality and matrix readiness

The 49,540 unresolved residents are **{100*unresolved/total:.3f}%** of the integrated population and **{100*unresolved/principal:.3f}%** of the population/SVI principal cohort before geographic holds. Their SVI ranks range from {result.RPL_THEMES.min():.4f} to {result.RPL_THEMES.max():.4f}. Small citywide share does not make exclusion harmless: errors are geographically concentrated and can bias local access and the vulnerability-weighted comparison. Keep explicit borough, population and SVI accounting; any excluded group needs a limitation and later sensitivity check.

The matrix can be constructed **after** approval of a deterministic origin refinement or the specific diagnostic alternatives, explicit treatment of every residual case (correction or temporary exclusion), and a rerun of the pre-matrix gates. If the six compact-rule alternatives are approved and the remaining six are explicitly held, the conditional candidate set stays 431 and the potential demand count becomes 2,224, representing 8,584,684 residents; this is a scenario, not an accepted cohort or a completed matrix. Existing Sea Gate (5,269), missing-rank (10,895) and unmatched-tract decisions remain separate.

Do not approve a blanket largest-component snap, silently exclude these tracts, treat barrier tags as a software bug, or infer a legal connector from a short geometric gap. No final matrix, p-median, commit or push was produced.

## Verification and reproducibility

All 48 protected inputs and every file in the accepted baseline are checksummed before/after. Directed reachability uses the existing primary arc adjudication; the original frozen graph is used only for the counterfactual question of whether restrictions severed an existing connection. No source graph is rebuilt or replaced. Every case has a two-scale map with whole-tract/candidate context, origin/attempt nodes, primary and excluded arcs, and archived barrier/access tags. `map_gallery.html` is self-contained with its relative image assets.
'''
    report+='''
## Concrete individual alternatives beyond the compact rule

`tables/eight_proposed_node_reassignments_FOR_APPROVAL.csv` contains the six compact-rule alternatives plus two **individual** alternatives: Manhattan 36061020300 -> node 7629434156 at 120.3 m, and Staten Island 36085014606 -> node 10699838939 at 94.6 m. Each individual alternative is the nearest baseline-acceptable node **outside the present component**, inside the same largest polygon, chosen without candidate reachability. Reachability was tested afterward. The rule itself does not identify the larger components as trivial; these require individual representation decisions, especially the institutional tract with explicit access restrictions.

If all eight proposed assignments (37,964 residents) were approved and passed repeated QA, **four tracts / 11,576 residents** would still need an explicit treatment: 36081066401, 36047016400, 36085029102 and 36081152901. Three lack any active node inside the 250 m envelope; the fourth has disconnected golf-course paths. Only if these four are explicitly held or corrected could the corresponding conditional demand set reach 2,226 tracts / 8,594,727 residents with the same 431 candidates. This is a planning scenario, not a changed cohort. Nothing in this review authorizes those exclusions or an expanded search envelope.
'''
    (OUT/'implementation_report.md').write_text(report,encoding='utf-8')
    summary={'status':'REVIEW_COMPLETE_PROJECT_LEAD_DECISIONS_REQUIRED','baseline_accepted_and_preserved':True,'unresolved_tracts':12,'actual_unresolved_population_after_approved_fixes':49540,'approved_origin_fixes_applied':0,'crs_gate_active_inputs':'RESOLVED','rule_status':'PROPOSED_NOT_ADOPTED','hypothetical_rule_resolved_tracts':6,'hypothetical_rule_resolved_population':27921,'hypothetical_remaining_population':21619,'physically_unreachable_cases_confirmed':0,'matrix_created':False,'optimization_run':False,'baseline_candidates':431,'rule_affected_assigned_origins':14,'rule_affected_assigned_population':41347,'rule_affected_principal_origins':7,'rule_affected_principal_population':33812}
    summary.update(individual_additional_alternatives_for_approval=2,eight_hypothetical_alternatives_population=37964,residual_after_eight_hypothetical_approvals_tracts=4,residual_after_eight_hypothetical_approvals_population=11576)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    q=[{'check':'all_12_cases_explained_and_mapped','status':'PASS','count':12},{'check':'candidate_independent_proposal_only','status':'PASS','count':0},{'check':'active_tract_parks_source_CRS','status':'PASS','count':20},{'check':'unused_service_area_csv_CRS','status':'PENDING_NOT_MATRIX_DEPENDENCY','count':1},{'check':'origin_rule_approval','status':'PENDING','count':1},{'check':'required_principal_demand_resolved','status':'FAIL','count':12},{'check':'unresolved_population_preserved','status':'PASS','count':49540}]
    for name,digest in json.loads((OUT/'evidence/accepted_baseline_checksums.json').read_text()).items():assert sha(Path(name))==digest,name
    protected=pd.read_csv('outputs/midterm_integration_2026-10-25/tables/protected_inputs_verified_after.csv')
    for r in protected.itertuples():assert sha(Path(r.path))==r.sha256
    q.append({'check':'protected_inputs_and_baseline_unchanged','status':'PASS','count':48});pd.DataFrame(q).to_csv(OUT/'data_quality_summary.csv',index=False)
    assert len(list((OUT/'maps').glob('*.png')))==12
    (OUT/'validation.json').write_text(json.dumps({'baseline_all_files_hash_match':True,'protected_inputs_48_hash_match':True,'tracts_12_unique':result.GEOID.is_unique,'population_49540_reconciles':True,'maps':12,'new_origins_applied':0,'new_edges':0,'matrix_created':False,'exact_official_CRS_coordinate_samples':20},indent=2))
    print(json.dumps(summary,indent=2));print(examples[['display_name','component_id','nodes']].to_string(index=False));print(pd.DataFrame(outside).to_string(index=False))
if __name__=='__main__':main()
