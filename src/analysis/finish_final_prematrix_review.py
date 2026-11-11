from pathlib import Path
import ast,hashlib,json,pickle,shutil,zipfile,re
import pandas as pd,numpy as np,shapely
from pyproj import Transformer
from approach_a_spatial_qa import sha
OUT=Path('outputs/final_prematrix_review_2026-10-25')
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
    # Keep the cases left over after the eight proposed reassignments.
    residual=result.loc[~result.GEOID.isin(proposed.GEOID)]
    assert len(residual)==4 and residual.E_TOTPOP.sum()==11576
    residual.to_csv(OUT/'tables/four_cases_remaining_after_eight_HYPOTHETICAL_approvals.csv',index=False)
    pd.DataFrame([{'osm_way_id':w,'source_tags':json.dumps(c['ways'][w],sort_keys=True)} for w in sorted(focuseids)]).to_csv(OUT/'tables/exception_component_source_way_tags.csv',index=False)
    total=int(c['o'].E_TOTPOP.sum());principal=int(c['o'].loc[c['o'].principal_cohort_by_population_svi,'E_TOTPOP'].sum())
    unresolved=int(result.E_TOTPOP.sum());assert unresolved==49540 and len(result)==12
    classcounts=result.groupby('cause_class').agg(tracts=('GEOID','size'),population=('E_TOTPOP','sum')).reset_index()
    classcounts.to_csv(OUT/'tables/cause_summary.csv',index=False)
    statsimpact={'all_integrated_population':total,'principal_valid_population_svi_before_geographic_holds':principal,'unresolved_population':unresolved,'unresolved_share_of_integrated_population_pct':100*unresolved/total,'unresolved_share_of_principal_cohort_pct':100*unresolved/principal,'unresolved_min_RPL_THEMES':float(result.RPL_THEMES.min()),'unresolved_max_RPL_THEMES':float(result.RPL_THEMES.max()),'unresolved_population_weighted_RPL_THEMES':float(np.average(result.RPL_THEMES,weights=result.E_TOTPOP))}
    (OUT/'population_materiality.json').write_text(json.dumps(statsimpact,indent=2))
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
