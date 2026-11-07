"""Finish review evidence and reconcile category-conflict labels; no upstream cleaning."""
from pathlib import Path
import json,hashlib,shutil,zipfile,collections,sqlite3,html,sys
import pandas as pd,numpy as np,geopandas as gpd,shapely,networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from approach_a_spatial_qa import read_gpkg,sha

def main(root=Path('.')):
    out=root/'outputs/midterm_integration_2026-10-25';tables=out/'tables'
    def save(df,name):df.to_csv(tables/name,index=False,lineterminator='\n')
    art=json.loads((root/'docs/current_artifacts.json').read_text());net=root/art['preferred_network_gpkg']
    p=pd.read_csv(tables/'all_property_screen_and_access.csv');look=root/'docs/candidate_screen_proposal_2026-10-19'
    ty=pd.read_csv(look/'typecategory_lookup_PROPOSED.csv').set_index('TYPECATEGORY').proposed_status
    su=pd.read_csv(look/'subcategory_lookup_PROPOSED.csv').set_index('SUBCATEGORY').proposed_override
    conflict=(p.TYPECATEGORY.map(ty).eq('ALLOW') & p.SUBCATEGORY.map(su).eq('EXCLUDE')) | (p.TYPECATEGORY.map(ty).eq('EXCLUDE') & p.SUBCATEGORY.map(su).eq('INHERIT'))
    assert not p.loc[conflict,'attribute_eligible'].any()
    p.loc[conflict,['category_status','category_reason']]=['REVIEW','CONFLICTING_TYPECATEGORY_SUBCATEGORY']
    save(p,'all_property_screen_and_access.csv');save(p.loc[p.category_status.eq('REVIEW')],'category_manual_review.csv')
    save(p.groupby(['TYPECATEGORY','SUBCATEGORY','JURISDICTION','category_status'],dropna=False).agg(properties=('park_property_id','size')).reset_index(),'applied_category_jurisdiction_lookup.csv')
    save(p.groupby(['borough','category_status'],dropna=False).agg(properties=('park_property_id','size'),at_0_5_acres=('eligible_acres_0.5','sum'),at_1_acre=('eligible_acres_1','sum'),at_2_acres=('eligible_acres_2','sum')).reset_index(),'candidate_acreage_sensitivity_by_borough.csv')
    pg=gpd.read_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry')
    pg['category_status']=pg.park_property_id.map(p.set_index('park_property_id').category_status);pg['category_reason']=pg.park_property_id.map(p.set_index('park_property_id').category_reason)
    pg.to_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry',driver='GPKG')
    origins=pd.read_csv(tables/'integrated_tract_origin_and_cohort_audit.csv',dtype={'GEOID':str,'origin_node':'Int64','original_nearest_node':'Int64'})
    unresolved=pd.read_csv(tables/'material_unresolved_principal_demand.csv',dtype={'GEOID':str,'origin_node':'Int64'})
    pri=pd.read_csv(root/'outputs/focused_reachability_review_2026-10-19/tables/all_44_origin_investigations.csv',dtype={'GEOID':str})
    old=origins.loc[origins.GEOID.isin(pri.GEOID)];save(old,'previous_44_status_under_primary_configuration.csv')
    cp=gpd.read_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='routable_property_crossing_proxies')
    print('Map unresolved origins and independent threshold diagnostics',flush=True)
    nodes=read_gpkg(net,'nodes',['osmid']);nodegeom=dict(zip(nodes.osmid,nodes.geometry))
    edges=read_gpkg(net,'edges',['u','v','key','length'],'u < v');policy=pd.read_csv(tables/'directed_arc_restriction_adjudication.csv')
    excluded=set(map(tuple,policy.loc[policy.derived_state.isin(['EXCLUDE','AMBIGUOUS_HOLD']),['u','v','key']].to_numpy()))
    edges['retained']=[(r.u,r.v,r.key) not in excluded for r in edges.itertuples()]
    G=nx.DiGraph();G.add_nodes_from(nodes.osmid)
    with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as con:
        for u,v,k in con.execute('select u,v,key from edges'):
            if (u,v,k) not in excluded:G.add_edge(u,v)
    anchors=set()
    for r in cp.itertuples():
        if r.can_approach_from_u:anchors.add(int(r.anchor_u))
        if r.can_approach_from_v:anchors.add(int(r.anchor_v))
    reach=set(anchors);q=collections.deque(anchors)
    while q:
        for u in G.predecessors(q.popleft()):
            if u not in reach:reach.add(u);q.append(u)
    sense=pd.read_csv(tables/'origin_component_threshold_sensitivity_NO_CANDIDATE_INPUT.csv',dtype={'GEOID':str,'node':'Int64'})
    sense['post_selection_reaches_candidate']=sense.node.isin(reach)
    save(sense,'origin_threshold_post_selection_reachability.csv')
    detail=sense.loc[sense.GEOID.isin(unresolved.GEOID)].merge(unresolved[['GEOID','borough','E_TOTPOP','origin_status','component_nodes']],on='GEOID')
    save(detail,'unresolved_origins_independent_alternative_diagnostics.csv')
    t=pd.read_csv(root/art['core_directory']/'tract_svi_join.csv',dtype={'GEOID':str});tg=gpd.GeoDataFrame(t[['GEOID','BoroName']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618).set_index('GEOID')
    localdir=out/'maps/unresolved_tracts';localdir.mkdir(exist_ok=True)
    for r in unresolved.itertuples():
        poly=tg.loc[r.GEOID].geometry;big=max(poly.geoms,key=lambda x:x.area) if poly.geom_type=='MultiPolygon' else poly;pos=big.representative_point();extent=pos.buffer(450).envelope
        fig,ax=plt.subplots(figsize=(10,8));gpd.GeoSeries([big],crs=32618).plot(ax=ax,facecolor='#f1f1f1',edgecolor='#65798c',linewidth=1)
        local=edges.iloc[edges.sindex.query(extent,predicate='intersects')]
        for state,col,label in [(True,'#a9b1b6','Retained primary arcs'),(False,'#b75d68','Excluded/held arcs')]:
            sub=local.loc[local.retained.eq(state)]
            if len(sub):sub.plot(ax=ax,color=col,linewidth=.8,label=label)
        nearparks=pg.iloc[pg.sindex.query(extent,predicate='intersects')]
        if len(nearparks):nearparks.plot(ax=ax,facecolor='#b8dfbd',edgecolor='#4e8a5a',alpha=.35)
        px=cp.iloc[cp.sindex.query(extent,predicate='intersects')]
        if len(px):px.plot(ax=ax,color='#16723f',marker='*',markersize=70,label='Validated candidate crossing')
        gpd.GeoSeries([pos.buffer(250).boundary],crs=32618).plot(ax=ax,color='#b98e2c',linestyle='--',linewidth=1,label='250 m QA envelope')
        ax.scatter(pos.x,pos.y,c='black',marker='+',s=85,label='Largest-part point-on-surface')
        original=nodegeom[int(r.original_nearest_node)];ax.scatter(original.x,original.y,c='#ab4195',s=55,label='Original frozen nearest node')
        if pd.notna(r.origin_node):
            pt=nodegeom[int(r.origin_node)];ax.scatter(pt.x,pt.y,c='#1465a7',marker='s',s=40,label='Primary assigned node')
        alts=sense.loc[sense.GEOID.eq(r.GEOID)&sense.node.notna()].drop_duplicates('node')
        for rr in alts.itertuples():
            pt=nodegeom[int(rr.node)];ax.scatter(pt.x,pt.y,facecolors='none',edgecolors='#df7c00',s=100)
            ax.annotate(f'>{rr.component_nodes_must_exceed} nodes', (pt.x,pt.y),xytext=(5,5),textcoords='offset points',fontsize=7)
        ax.set_xlim(extent.bounds[0],extent.bounds[2]);ax.set_ylim(extent.bounds[1],extent.bounds[3]);ax.set_aspect('equal');ax.tick_params(labelsize=7)
        ax.set_title(f'{r.GEOID} | {r.borough} | {int(r.E_TOTPOP):,} residents\n{r.origin_status}; existing component nodes: {r.component_nodes}')
        ax.legend(loc='upper left',fontsize=7);fig.text(.02,.015,'Orange rings: independent threshold alternatives, NOT adopted. Maps do not verify physical access. EPSG:32618.',fontsize=8)
        fig.savefig(localdir/f'{r.GEOID}.png',dpi=140,bbox_inches='tight');plt.close(fig)
    # Correction lines are displacement diagnostics, never added graph connectors.
    corrections=pd.read_csv(tables/'all_origin_corrections_over_100m.csv',dtype={'GEOID':str,'origin_node':'Int64','original_nearest_node':'Int64'})
    lines=gpd.GeoSeries([shapely.LineString([nodegeom[int(r.original_nearest_node)],nodegeom[int(r.origin_node)]]) for r in corrections.itertuples()],crs=32618)
    fig,ax=plt.subplots(figsize=(9,9));tg.dissolve(by='BoroName').plot(ax=ax,color='#eef0f2',edgecolor='#aaa',linewidth=.5)
    lines.plot(ax=ax,color='#cc6b18',linewidth=2)
    gpd.GeoSeries([nodegeom[int(n)] for n in corrections.origin_node],crs=32618).plot(ax=ax,color='#185f99',markersize=10)
    ax.set_title(f'All {len(corrections)} origin corrections >100 m');ax.set_axis_off();fig.text(.02,.015,'Orange: displacement from prior node; blue: assigned node. Lines are NOT network connections.',fontsize=8)
    fig.savefig(out/'maps/origin_corrections_over_100m.png',dpi=150,bbox_inches='tight');plt.close(fig)
    gallery=(out/'map_gallery.html').read_text(encoding='utf-8').replace('</html>','')+'<h2>Individual unresolved tracts</h2>'
    for path in sorted(localdir.glob('*.png')):gallery+=f'<h3>{path.stem}</h3><img src="maps/unresolved_tracts/{path.name}">'
    (out/'map_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    # Validate graph policy precedence independently from the run's output counts.
    import ast
    tree=ast.parse((root/'src/analysis/build_midterm.py').read_text());mainfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    fn=next(n for n in mainfn.body if isinstance(n,ast.FunctionDef) and n.name=='decide');ns={'positive':{'yes','designated','permissive'}}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'policy_test','exec'),ns);decide=ns['decide']
    cases=[({'foot':'private','access':'yes'},False,'EXCLUDE'),({'foot':'no','foot:conditional':'yes @ (Mo-Fr)'},False,'EXCLUDE'),({'access':'private','foot':'yes'},False,'KEEP_OVERRIDE'),({'access':'no'},False,'EXCLUDE'),({'access':'customers'},False,'KEEP_FLAG'),({'foot':'customers'},False,'AMBIGUOUS_HOLD'),({'foot':'destination'},False,'AMBIGUOUS_HOLD'),({'barrier':'gate'},True,'KEEP_FLAG'),({'barrier':'gate','locked':'yes','foot':'yes'},True,'EXCLUDE'),({'access:conditional':'no @ (night)'},False,'KEEP_FLAG')]
    for tags,node,expected in cases:assert decide(tags,node)[0]==expected,(tags,expected)
    from midterm_matrix import reverse_distances
    test=nx.DiGraph();test.add_weighted_edges_from([(1,2,5),(2,3,7),(4,3,2)],weight='length');test.add_node(5)
    d=reverse_distances(test,[(3,2),(2,10)])
    assert d=={3:2,2:9,4:4,1:14} and 5 not in d and reverse_distances(test,[(1,0)])=={1:0}
    # Distinct source-way permissions never collapse into a transferable override.
    assert decide({'access':'no'})[0]=='EXCLUDE' and decide({'foot':'yes'})[0]=='KEEP'
    summary=json.loads((out/'summary.json').read_text())
    summary['original_44_now_assigned_with_any_candidate_route']=int((old.origin_status.eq('ASSIGNED')&old.finite_route_to_candidate).sum())
    summary['additional_no_origin_tracts']=int(unresolved.origin_status.eq('ORIGIN_MANUAL_REVIEW').sum())
    summary['additional_no_origin_population']=int(unresolved.loc[unresolved.origin_status.eq('ORIGIN_MANUAL_REVIEW'),'E_TOTPOP'].sum())
    summary['additional_assigned_without_route_tracts']=int(unresolved.origin_status.eq('ASSIGNED').sum())
    summary['additional_assigned_without_route_population']=int(unresolved.loc[unresolved.origin_status.eq('ASSIGNED'),'E_TOTPOP'].sum())
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    # Read-only source documentation evidence: geodatabase CRS is not CSV-export CRS.
    (out/'source_crs_provenance_note.md').write_text('The existing tract PDF identifies the geodatabase CRS as EPSG:2263 (NAD83 New York Long Island feet). The archived CSV WKT is longitude/latitude. The geodatabase metadata does not establish the CRS of this CSV export. EPSG:4326 remains an explicit prior inference; EPSG:32618 is the approved working CRS. No source data were changed.\n')
    report=(out/'implementation_report.md').read_text(encoding='utf-8')
    report+='\n## Focused gate findings\n\n'+f"Three tracts have no acceptable within-envelope origin ({summary['additional_no_origin_population']:,} residents). Nine retain an assigned node but cannot reach any screened candidate ({summary['additional_assigned_without_route_population']:,} residents). The original 44-case cohort now has {summary['original_44_now_assigned_with_any_candidate_route']} assigned origins with a route under the new policy; see its full reconciliation table.\n\n"
    report+=unresolved[['GEOID','borough','E_TOTPOP','origin_status','component_nodes']].to_csv(index=False)
    report+='\nIndependent component-size sensitivity alternatives are mapped and assessed only AFTER selection. They are not adopted or selected for reaching parks. Crossing-free candidate properties and ambiguous categories remain explicit records. All category/subcategory conflicts are REVIEW, including allowed/excluded conflicts.\n\nThe gate-protected matrix job is available in src/analysis/midterm_matrix.py; it refuses the current failing QA register. Unit checks verify directed reverse costs with boundary offsets and ten restriction-precedence cases. No matrix values, dimensions or modeled population are certified while these gates fail.\n'
    (out/'implementation_report.md').write_text(report,encoding='utf-8')
    validation={'policy_precedence_cases_passed':len(cases),'directed_offset_shortest_path_test':'PASS','protected_inputs_unchanged':True,'all_tracts_retained':len(origins),'category_conflicts_in_review':int(conflict.sum()),'individual_unresolved_maps':len(list(localdir.glob('*.png'))),'matrix_gate':'BLOCKED_AS_REQUIRED'}
    checks=pd.read_csv(tables/'protected_inputs_verified_after.csv')
    for r in checks.itertuples():assert sha(root/r.path)==r.sha256
    assert len(list(localdir.glob('*.png')))==len(unresolved)
    (out/'validation.json').write_text(json.dumps(validation,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
