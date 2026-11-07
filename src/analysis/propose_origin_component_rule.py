"""Candidate-independent component QA proposal; simulate, never promote origins."""
from pathlib import Path
import ast,json,pickle,collections
import pandas as pd,numpy as np,shapely,geopandas as gpd
OUT=Path('outputs/final_prematrix_review_2026-10-25')

def main():
    with (OUT/'evidence/review_context.pkl').open('rb') as f:c=pickle.load(f)
    nodes=c['nodes'];edges=c['edges'];stats=c['stats'];o=c['o'];tg=c['tg'];ways=c['ways'];reach=c['reach']
    through={'residential','living_street','unclassified','tertiary','secondary','primary','trunk','road','tertiary_link','secondary_link','primary_link'}
    allowedlocal={'footway','path','steps','pedestrian','cycleway','service'}
    def ids(v):
        s=str(v);return ast.literal_eval(s) if s.startswith('[') else [int(s)]
    semantic=[]
    for r in edges.loc[edges.retained].itertuples():
        ts=[ways[int(w)] for w in ids(r.osmid)];hw={t.get('highway','') for t in ts}
        semantic.append({'component_id':r.component_id,'through_street_edge':bool(hw&through),'local_way_types_only':hw.issubset(allowedlocal),'explicit_foot_designation':any(t.get('foot')=='designated' for t in ts)})
    sem=pd.DataFrame(semantic).groupby('component_id').agg(through_street_edges=('through_street_edge','sum'),local_way_types_only=('local_way_types_only','all'),explicit_foot_designation_edges=('explicit_foot_designation','sum')).reset_index()
    stats=stats.merge(sem,on='component_id',how='left').fillna({'through_street_edges':0,'local_way_types_only':False,'explicit_foot_designation_edges':0})
    # A flag for review, not proof of bad mapping or physical inaccessibility.
    stats['trivial_size_flag']=stats.nodes.le(2)
    stats['compact_local_fragment_flag']=stats.nodes.between(3,20)&stats.bbox_diagonal_m.le(400)&stats.physical_nonloop_length_m.le(1500)&stats.through_street_edges.eq(0)&stats.local_way_types_only
    stats['proposed_review_flag']=stats.trivial_size_flag|stats.compact_local_fragment_flag
    stats.to_csv(OUT/'tables/proposed_component_rule_all_components.csv',index=False)
    flagged=set(stats.loc[stats.proposed_review_flag,'component_id']);nodes['proposed_component_review']=nodes.component_id.isin(flagged)
    tree=shapely.STRtree(nodes.geometry.to_numpy());rows=[]
    for r in o.itertuples():
        geom=tg.loc[r.GEOID].geometry;big=max(geom.geoms,key=lambda p:p.area) if geom.geom_type=='MultiPolygon' else geom;pos=big.representative_point()
        # This selection sees no candidate IDs, proxies, routes, reachability or population weights.
        inside=nodes.iloc[tree.query(big,predicate='covers')].copy();inside['pos_distance_m']=inside.geometry.distance(pos)
        eligible=inside.loc[inside.active&inside.ordinary_incident&~inside.proposed_component_review&inside.pos_distance_m.le(250)].sort_values(['pos_distance_m','osmid'])
        alt=eligible.iloc[0] if len(eligible) else None
        baseline=int(r.origin_node) if pd.notna(r.origin_node) else None;cid=c['cm'][baseline] if baseline is not None else c['cm'][int(r.original_nearest_node)]
        nid=int(alt.osmid) if alt is not None else None
        rows.append({'GEOID':r.GEOID,'borough':r.borough,'E_TOTPOP':r.E_TOTPOP,'principal_svi_population_cohort':r.principal_cohort_by_population_svi,'baseline_origin_node':baseline,'baseline_status':r.origin_status,'component_id':cid,'component_flagged':cid in flagged,'proposal_changes_assigned_node':baseline is not None and nid!=baseline,'proposed_node_DIAGNOSTIC_ONLY':nid,'proposed_pos_distance_m':float(alt.pos_distance_m) if alt is not None else None,'proposed_component_id':c['cm'][nid] if nid is not None else None,'proposed_component_nodes':c['sizes'][c['cm'][nid]] if nid is not None else None,'inside_same_largest_polygon':bool(big.covers(alt.geometry)) if alt is not None else None,'candidate_data_used_for_selection':False})
    result=pd.DataFrame(rows)
    # Post-selection assessment is kept in separate columns; it never changes the node choice.
    result['post_selection_reaches_candidate']=result.proposed_node_DIAGNOSTIC_ONLY.isin(reach)
    result['baseline_reaches_candidate']=result.baseline_origin_node.isin(reach)
    result.to_csv(OUT/'tables/proposed_rule_impact_all_2325_tracts.csv',index=False)
    affected=result.loc[result.component_flagged&result.baseline_origin_node.notna()]
    affected.to_csv(OUT/'tables/proposed_rule_affected_assigned_origins.csv',index=False)
    falsepositives=affected.loc[affected.baseline_reaches_candidate]
    falsepositives.to_csv(OUT/'tables/proposed_rule_possible_false_positives.csv',index=False)
    focus=result.loc[result.GEOID.isin(c['focus'].GEOID)]
    focus.to_csv(OUT/'tables/proposed_rule_12_exception_simulation.csv',index=False)
    dist=stats.assign(size_bin=pd.cut(stats.nodes,bins=[0,1,2,5,10,20,50,100,200,1000,float('inf')],include_lowest=True)).groupby('size_bin',observed=True).agg(components=('component_id','size'),nodes=('nodes','sum'),proposed_flags=('proposed_review_flag','sum')).reset_index();dist.to_csv(OUT/'tables/component_distribution_size_bins.csv',index=False)
    summary={'status':'PROPOSAL_ONLY_NOT_ADOPTED','flagged_components':len(flagged),'compact_local_components':int(stats.compact_local_fragment_flag.sum()),'trivial_components':int(stats.trivial_size_flag.sum()),'affected_assigned_tracts_all':len(affected),'affected_population_all':int(affected.E_TOTPOP.sum()),'affected_assigned_populated_tracts':int(affected.E_TOTPOP.gt(0).sum()),'affected_principal_cohort_tracts':int(affected.principal_svi_population_cohort.sum()),'affected_principal_cohort_population':int(affected.loc[affected.principal_svi_population_cohort,'E_TOTPOP'].sum()),'baseline_reachable_affected_tracts_possible_false_positives':len(falsepositives),'baseline_reachable_affected_population':int(falsepositives.E_TOTPOP.sum()),'focus_12_flagged_assigned_origins':int((focus.component_flagged&focus.baseline_origin_node.notna()).sum()),'focus_12_hypothetically_reachable_after_rule':int(focus.post_selection_reaches_candidate.sum()),'focus_12_hypothetically_reachable_population':int(focus.loc[focus.post_selection_reaches_candidate,'E_TOTPOP'].sum()),'focus_12_still_unresolved_population':int(focus.loc[~focus.post_selection_reaches_candidate,'E_TOTPOP'].sum()),'actual_origins_changed':0}
    (OUT/'component_rule_proposal.json').write_text(json.dumps({'summary':summary,'numeric_rule':{'flag_1':'component nodes <=2 (includes isolated nodes)','flag_2':'3..20 nodes AND bbox diagonal <=400 m AND sum retained physical non-self-loop edge lengths <=1500 m AND no residential/living_street/unclassified/tertiary/secondary/primary/trunk/road/link way AND all ways footway/path/steps/pedestrian/cycleway/service'},'action':'QA_REVIEW flag; never remove graph components. Under explicit approval, a replacement may be selected as the nearest baseline-acceptable node on an unflagged component inside the same largest polygon and <=250 m, with node-ID tie break. Do not automatically apply to protected restriction boundaries or potentially legitimate local paths; review exceptions.','safeguards':['Candidate-independent selection.','No requirement to use the largest citywide component.','Tag-specific indoor/level-step guard retained.','No artificial connectors or dropped residents.','Components >20 can still be problematic; explicit reachability gate remains.','Missing legitimate local access or island separation requires review, not automatic rejection.'],'status':'UNAPPROVED'},indent=2))
    # Component-to-other-network gaps diagnose representation; no connector is created.
    gaps=[];componentproperties=[]
    crossings=pd.read_csv('outputs/midterm_integration_2026-10-25/tables/all_crossing_diagnostics.csv')
    for r in c['records']:
        cid=r['primary_component_id']
        if r['primary_component_size']>1000:continue
        members=nodes.loc[nodes.component_id.eq(cid)];others=nodes.loc[nodes.active&nodes.component_id.ne(cid)];otree=shapely.STRtree(others.geometry.to_numpy());ix=otree.nearest(members.geometry.to_numpy());dd=shapely.distance(members.geometry.to_numpy(),others.geometry.to_numpy()[ix]);i=int(np.argmin(dd));a=members.iloc[i];b=others.iloc[int(ix[i])]
        gaps.append({'GEOID':r['GEOID'],'node_on_attempt_component':int(a.osmid),'nearest_other_active_node':int(b.osmid),'node_gap_m_DIAGNOSTIC_ONLY':float(dd[i]),'other_component':int(b.component_id),'other_component_size':int(b.component_nodes),'not_a_verified_connector':True})
        sub=crossings.loc[crossings.component_id.eq(cid)]
        for pid,gr in sub.groupby('park_property_id'):
            park=c['pg'].loc[c['pg'].park_property_id.eq(pid)].iloc[0]
            componentproperties.append({'GEOID':r['GEOID'],'park_property_id':pid,'name':park.display_name,'attribute_eligible':park.attribute_eligible,'routable':park.preliminary_candidate_routable,'crossings':len(gr),'passes':int(gr.status.eq('PROVISIONAL_QA_PASS').sum()),'reasons':';'.join(sorted(set(gr.reasons.dropna())))})
    pd.DataFrame(gaps).to_csv(OUT/'tables/exception_component_nearest_node_gaps.csv',index=False)
    pd.DataFrame(componentproperties).to_csv(OUT/'tables/properties_with_crossings_on_exception_components.csv',index=False)
    print(json.dumps(summary,indent=2));print(focus[['GEOID','component_flagged','proposed_node_DIAGNOSTIC_ONLY','proposed_pos_distance_m','post_selection_reaches_candidate']].to_string(index=False))
if __name__=='__main__':main()
