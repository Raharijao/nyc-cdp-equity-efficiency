"""Audited integration using existing cleaned inputs and approved midterm decisions."""
from pathlib import Path
import ast,collections,gzip,hashlib,heapq,html,json,pickle,shutil
from xml.sax.saxutils import escape
import numpy as np,pandas as pd,geopandas as gpd,networkx as nx,shapely
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from approach_a_spatial_qa import BORO,sha

REPAIRS={'B007','B030','B082','B166','M039','M107','M141','M144','Q012B','R129','X039','X092','X101','X148B'}
def integrate(root,out,c):
    # Routing view is constructed independently of all origin/candidate selections.
    G=c['G'];nodes=c['nodes'];edges=c['edges'];ways=c['ways'];dc=c['dc'];ds=c['ds'];arcs=c['arcs']
    core=c['core'];p=c['p'].copy();t=c['t'].copy();protected=c['protected']
    for sub in ['tables','maps','routing_view']:(out/sub).mkdir(exist_ok=True,parents=True)
    def save(df,name):df.to_csv(out/'tables'/name,index=False,lineterminator='\n')
    config={
      'status':'PROJECT_LEAD_APPROVED_MIDTERM_CONFIGURATION','recorded_date':'2026-10-25','midterm_date':'2026-10-28',
      'approval_source':'User supplied planning memo and attached project-lead APPROVED decision in current chat',
      'working_crs':'EPSG:32618','routing_cost':'frozen edge length meters',
      'source_network':'unchanged frozen 2026-10-18','primary_acres':1,'sensitivity_acres':[.5,2],
      'acreage_interpretation':'TOTAL PROPERTY AREA, not usable operational CDP area',
      'repairs_accepted':sorted(REPAIRS),'source_geometry_preserved':True,
      'origin_rule':'largest polygon point-on-surface; nearest acceptable retained node inside that polygon within 250m; no candidate input',
      'origin_acceptability_implementation':'has retained incident arc; component >2 nodes; at least one non-indoor, non-level-only retained incident source segment. Components >2 are NOT assumed to reach candidates.',
      'origin_component_size_sensitivity':[2,10,50,100],
      'origin_acceptability_limitation':'The memo does not quantify trivial components. >2 is a minimal structural interpretation; additional thresholds are reported only, not selected by candidate reachability.',
      'gate_interpretation':'not tagged locked and no explicit prohibition is retained with sensitivity flag; physical unlocked status is not established',
      'unclassified_general_access':'manual hold; not silently considered public',
      'directional_foot_tags':'manual hold pending explicit directional interpretation',
      'matrix_cost':'minimum directed network cost plus proportional same-edge offset over all validated property crossings; no off-network origin connector',
      'nonfinite_cells':'retain infinity for disconnected pairs; each included demand must reach >=1 candidate',
      'optimization_authorized':False,'csv_source_crs':'prior inferred EPSG:4326; provenance verification remains distinct from approved working CRS'}
    (out/'approved_configuration.json').write_text(json.dumps(config,indent=2))
    print('Export derived primary routing view',flush=True)
    with gzip.open(out/'routing_view/primary_walk.graphml.gz','wt',encoding='utf-8') as f:
        f.write('<?xml version="1.0"?><graphml xmlns="http://graphml.graphdrawing.org/xmlns"><key id="crs" for="graph" attr.name="crs" attr.type="string"/><key id="x" for="node" attr.name="x" attr.type="double"/><key id="y" for="node" attr.name="y" attr.type="double"/><key id="l" for="edge" attr.name="length" attr.type="double"/><key id="k" for="edge" attr.name="original_key" attr.type="int"/><key id="w" for="edge" attr.name="original_osm_way_ids" attr.type="string"/><graph edgedefault="directed"><data key="crs">EPSG:4326</data>')
        for r in nodes.to_crs(4326).itertuples():f.write(f'<node id="{int(r.osmid)}"><data key="x">{r.geometry.x}</data><data key="y">{r.geometry.y}</data></node>')
        for i,(u,v,k,l,w,state) in enumerate(arcs):f.write(f'<edge id="{i}" source="{u}" target="{v}"><data key="l">{l}</data><data key="k">{k}</data><data key="w">{escape(w)}</data></edge>')
        f.write('</graph></graphml>')
    conservative=root/'outputs/focused_reachability_review_2026-10-19/routing_view/provisional_restricted_walk.graphml.gz'
    (out/'routing_view/conservative_sensitivity_reference.json').write_text(json.dumps({'path':conservative.relative_to(root).as_posix(),'sha256':sha(conservative),'role':'secondary sensitivity only; preserved unchanged'},indent=2))
    save(pd.DataFrame([{'view':'frozen','directed_arcs':1097026,'nodes':len(nodes),'weak_components':3216},{'view':'primary','directed_arcs':len(arcs),'nodes':len(nodes),'weak_components':len(ds)},{'view':'conservative_sensitivity','directed_arcs':1075080,'nodes':len(nodes),'weak_components':9967}]),'routing_view_comparison.csv')

    # Candidate-independent origins precede candidate filtering and crossing extraction.
    print('Assign candidate-independent tract nodes',flush=True)
    def sourceids(value):
        s=str(value);return ast.literal_eval(s) if s.startswith('[') else [int(s)]
    ordinary_nodes=set()
    for r in edges.loc[edges.derived_keep].itertuples():
        ts=[ways[int(w)]['tags'] for w in sourceids(r.osmid)]
        if all(x.get('indoor')!='yes' and not (x.get('highway')=='steps' and 'level' in x) for x in ts):ordinary_nodes.update([int(r.u),int(r.v)])
    nodes['component_id']=nodes.osmid.map(dc);nodes['component_nodes']=nodes.component_id.map(ds)
    nodes['has_routable_incident_arc']=[G.degree(int(n))>0 for n in nodes.osmid]
    nodes['ordinary_incident']=nodes.osmid.isin(ordinary_nodes)
    nodes['acceptable_origin_node']=nodes.has_routable_incident_arc & nodes.ordinary_incident & nodes.component_nodes.gt(2)
    tree=shapely.STRtree(nodes.geometry.to_numpy());nodegeom=c['nodegeom'];old=c['lc'].set_index('GEOID')
    tg=gpd.GeoDataFrame(t[['GEOID','BoroName','E_TOTPOP','RPL_THEMES']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618)
    originrows=[];originpoints=[];pospoints=[];sensitivity=[]
    for r in tg.itertuples():
        parts=list(r.geometry.geoms) if r.geometry.geom_type=='MultiPolygon' else [r.geometry];big=max(parts,key=lambda x:x.area);pos=big.representative_point();pospoints.append(pos)
        ix=tree.query(big,predicate='covers');inside=nodes.iloc[ix].copy();inside['distance_m']=inside.geometry.distance(pos)
        base=inside.loc[inside.has_routable_incident_arc & inside.ordinary_incident & inside.distance_m.le(250)].sort_values(['distance_m','osmid'])
        for threshold in [2,10,50,100]:
            sub=base.loc[base.component_nodes.gt(threshold)];rr=sub.iloc[0] if len(sub) else None
            sensitivity.append({'GEOID':r.GEOID,'component_nodes_must_exceed':threshold,'node':int(rr.osmid) if rr is not None else None,'displacement_m':float(rr.distance_m) if rr is not None else None,'uses_candidates':False})
        eligible=base.loc[base.acceptable_origin_node];chosen=eligible.iloc[0] if len(eligible) else None
        reason='SEA_GATE_ACCESS_REVIEW' if r.GEOID=='36047033600' else ('ORIGIN_MANUAL_REVIEW' if chosen is None else '')
        if reason:chosen=None
        nid=int(chosen.osmid) if chosen is not None else None;previous=int(old.loc[r.GEOID,'nearest_node'])
        geom=nodegeom[nid] if nid is not None else None;originpoints.append(geom)
        originrows.append({'GEOID':r.GEOID,'borough':r.BoroName,'E_TOTPOP':r.E_TOTPOP,'RPL_THEMES':r.RPL_THEMES,'rank_unavailable':pd.isna(r.RPL_THEMES),
          'original_nearest_node':previous,'original_snap_m':old.loc[r.GEOID,'snap_m'],'origin_node':nid,'origin_status':reason or 'ASSIGNED',
          'pos_to_origin_m':pos.distance(geom) if geom is not None else None,'original_to_assigned_node_m':nodegeom[previous].distance(geom) if geom is not None else None,
          'origin_changed':nid is not None and nid!=previous,'inside_largest_polygon':bool(big.covers(geom)) if geom is not None else False,
          'component_id':dc[nid] if nid is not None else None,'component_nodes':ds[dc[nid]] if nid is not None else None,
          'candidate_independent':True,'acceptable_nodes_inside_250m':len(eligible),'preliminary_matrix_eligible':not bool(reason)})
    origins=pd.DataFrame(originrows);origins['origin_node']=origins.origin_node.astype('Int64')
    save(pd.DataFrame(sensitivity),'origin_component_threshold_sensitivity_NO_CANDIDATE_INPUT.csv')
    origin_gdf=gpd.GeoDataFrame(origins,geometry=originpoints,crs=32618)

    print('Apply accepted geometry fields and explicit category lookup',flush=True)
    repairs=pd.read_csv(core/'parks_geometry_repair_review.csv');assert set(repairs.park_property_id)==REPAIRS
    p['analysis_wkt']=p.multipolygon;p['repair_accepted']=p.park_property_id.isin(REPAIRS)
    repair_map=repairs.set_index('park_property_id').proposed_wkt
    p.loc[p.repair_accepted,'analysis_wkt']=p.loc[p.repair_accepted,'park_property_id'].map(repair_map)
    repairs['review_status']='PROJECT_LEAD_VISUAL_QA_ACCEPTED_2026_10_25';save(repairs.drop(columns=['original_wkt','proposed_wkt']),'accepted_geometry_repairs.csv')
    p['borough']=p.BOROUGH.map(BORO)
    pg=gpd.GeoDataFrame(p[['park_property_id','borough','display_name','TYPECATEGORY','SUBCATEGORY','JURISDICTION','acres_reported','repair_accepted']].copy(),geometry=shapely.from_wkt(p.analysis_wkt),crs=4326).to_crs(32618)
    assert pg.geometry.is_valid.all()
    lookup=root/'docs/candidate_screen_proposal_2026-10-19'
    typ=pd.read_csv(lookup/'typecategory_lookup_PROPOSED.csv').set_index('TYPECATEGORY').proposed_status.to_dict()
    sub=pd.read_csv(lookup/'subcategory_lookup_PROPOSED.csv').set_index('SUBCATEGORY').proposed_override.to_dict()
    jur=pd.read_csv(lookup/'jurisdiction_lookup_PROPOSED.csv').fillna('').set_index('JURISDICTION').jurisdiction_proposed_status.to_dict()
    # Broad ambiguous source values stay REVIEW. No name-based guessing of triangles versus plazas.
    rules=[]
    for r in p.itertuples():
        ty=typ.get(r.TYPECATEGORY,'REVIEW');su=sub.get(r.SUBCATEGORY,'REVIEW');ju=jur.get(r.JURISDICTION,'REVIEW');reasons=[]
        if str(r.RETIRED_normalized).lower()=='true':status='EXCLUDE';reasons.append('RETIRED')
        elif (ty=='ALLOW' and su=='EXCLUDE') or (ty=='EXCLUDE' and su=='INHERIT'):
            status='REVIEW';reasons.append('CONFLICTING_TYPECATEGORY_SUBCATEGORY')
        elif ty=='EXCLUDE' or su=='EXCLUDE':status='EXCLUDE';reasons.append('EXCLUDED_CATEGORY_OR_SUBCATEGORY')
        elif ty!='ALLOW' or su!='INHERIT' or ju!='PASS':
            status='REVIEW'
            if ty!='ALLOW':reasons.append('TYPECATEGORY_REVIEW')
            if su!='INHERIT':reasons.append('SUBCATEGORY_AMBIGUOUS_SPECIALIZED_OR_CONFLICT')
            if ju!='PASS':reasons.append('JURISDICTION_REVIEW')
        else:status='ALLOW'
        rules.append({'park_property_id':r.park_property_id,'category_status':status,'category_reason':';'.join(reasons),'joint_jurisdiction':str(r.JURISDICTION).startswith('DPR') and r.JURISDICTION!='DPR'})
    pg=pg.merge(pd.DataFrame(rules),on='park_property_id');pg['attribute_eligible']=pg.category_status.eq('ALLOW') & pg.acres_reported.ge(1)
    for threshold in [.5,1,2]:pg['eligible_acres_'+str(threshold)]=pg.category_status.eq('ALLOW') & pg.acres_reported.ge(threshold)
    save(pg.groupby(['TYPECATEGORY','SUBCATEGORY','JURISDICTION','category_status'],dropna=False).agg(properties=('park_property_id','size')).reset_index(),'applied_category_jurisdiction_lookup.csv')
    save(pg.groupby(['borough','category_status'],dropna=False).agg(properties=('park_property_id','size'),at_0_5_acres=('eligible_acres_0.5','sum'),at_1_acre=('eligible_acres_1','sum'),at_2_acres=('eligible_acres_2','sum')).reset_index(),'candidate_acreage_sensitivity_by_borough.csv')
    from midterm_crossings import extract
    proxies=extract(pg,edges,nodegeom,dc,ways,c['special_nodes'],c['special_xy'],c['decide'])
    # Preserve directionality: a boundary point can be approached only on a retained directed arc.
    arc_signatures={(u,v,str(w),round(l,6)) for u,v,k,l,w,state in arcs}
    for side in ['u','v']:proxies['can_approach_from_'+side]=False
    for i,r in proxies.loc[proxies.status.eq('PROVISIONAL_QA_PASS')].iterrows():
        if r.kind=='EXISTING_SHARED_NODE':a=b=G.degree(int(r.anchor_u))>0
        else:
            a=(int(r.u),int(r.v),str(r.osm_way_id),round(r.edge_frozen_length_m,6)) in arc_signatures
            b=(int(r.v),int(r.u),str(r.osm_way_id),round(r.edge_frozen_length_m,6)) in arc_signatures
        proxies.loc[i,['can_approach_from_u','can_approach_from_v']]=[a,b]
        if not (a or b):proxies.loc[i,['status','reasons']]=['REVIEW','NO_RETAINED_DIRECTED_APPROACH']
    passed=proxies.loc[proxies.status.eq('PROVISIONAL_QA_PASS')].copy()
    counts=passed.groupby('park_property_id').size();pg['validated_proxy_count']=pg.park_property_id.map(counts).fillna(0).astype(int)
    pg['access_proxy_status']=np.where(pg.validated_proxy_count.gt(0),'COMPUTATIONALLY_VALIDATED_OSM_BOUNDARY_CROSSING','NO_VALIDATED_OSM_BOUNDARY_CROSSING')
    pg['preliminary_candidate_routable']=pg.attribute_eligible & pg.validated_proxy_count.gt(0)
    candidates=pg.loc[pg.preliminary_candidate_routable].copy();cp=passed.loc[passed.park_property_id.isin(candidates.park_property_id)].copy()
    save(proxies.drop(columns='geometry'),'all_crossing_diagnostics.csv');save(pg.drop(columns='geometry'),'all_property_screen_and_access.csv')
    save(pg.loc[pg.attribute_eligible & ~pg.preliminary_candidate_routable].drop(columns='geometry'),'candidate_access_exceptions.csv')
    save(pg.loc[pg.category_status.eq('REVIEW')].drop(columns='geometry'),'category_manual_review.csv')
    save(candidates.groupby('borough').agg(candidates=('park_property_id','size'),proxies=('validated_proxy_count','sum')).reset_index(),'routable_candidate_counts_by_borough.csv')
    p.to_csv(out/'tables/parks_analysis_geometry_with_original.csv',index=False)

    print('Run directed reachability and common-cohort accounting',flush=True)
    anchors=set()
    for r in cp.itertuples():
        if r.can_approach_from_u:anchors.add(int(r.anchor_u))
        if r.can_approach_from_v:anchors.add(int(r.anchor_v))
    reach=set(anchors);q=collections.deque(anchors)
    while q:
        for u in G.predecessors(q.popleft()):
            if u not in reach:reach.add(u);q.append(u)
    origins['finite_route_to_candidate']=origins.origin_node.isin(reach)
    reasons=[]
    for r in origins.itertuples():
        rs=[]
        if r.GEOID=='36085990100':rs.append('NO_PRIMARY_POPULATION_OR_SVI_RECORD')
        elif pd.isna(r.E_TOTPOP):rs.append('MISSING_PRIMARY_POPULATION')
        elif r.E_TOTPOP<=0:rs.append('ZERO_POPULATION')
        if r.E_TOTPOP>0 and pd.isna(r.RPL_THEMES):rs.append('MISSING_RPL_THEMES_COMMON_COHORT')
        if r.origin_status!='ASSIGNED':rs.append(r.origin_status)
        if r.origin_status=='ASSIGNED' and not r.finite_route_to_candidate:rs.append('NO_REACHABLE_ROUTABLE_CANDIDATE')
        reasons.append(';'.join(rs))
    origins['exclusion_or_block_reason']=reasons
    origins['principal_cohort_by_population_svi']=origins.E_TOTPOP.gt(0)&origins.RPL_THEMES.between(0,1)&~origins.GEOID.eq('36085990100')
    origins['principal_model_eligible']=origins.principal_cohort_by_population_svi & origins.origin_status.eq('ASSIGNED') & origins.finite_route_to_candidate
    origins['preliminary_matrix_eligible']=origins.principal_model_eligible
    # Additional failures are material gates, never silently treated as approved exclusions.
    unresolved=origins.loc[origins.principal_cohort_by_population_svi & ~origins.GEOID.eq('36047033600') & ~origins.principal_model_eligible]
    origins['exclusion_or_block_class']=np.where(origins.principal_model_eligible,'INCLUDED_PENDING_GLOBAL_GATES',np.where(origins.GEOID.isin(unresolved.GEOID),'UNAPPROVED_QA_BLOCK','APPROVED_COHORT_EXCLUSION'))
    save(origins,'integrated_tract_origin_and_cohort_audit.csv');save(origins.loc[origins.origin_status.ne('ASSIGNED') | ~origins.finite_route_to_candidate],'origin_assignment_exceptions.csv')
    save(unresolved,'material_unresolved_principal_demand.csv')
    corrections=origins.loc[origins.origin_changed & ((origins.pos_to_origin_m>100)|(origins.original_to_assigned_node_m>100))]
    save(corrections,'all_origin_corrections_over_100m.csv')
    save(origins[['pos_to_origin_m','original_to_assigned_node_m']].describe(percentiles=[.5,.9,.95,.99]).reset_index(),'origin_displacement_distribution.csv')
    accounting=origins.groupby(['exclusion_or_block_class','exclusion_or_block_reason','borough'],dropna=False).agg(tracts=('GEOID','size'),population=('E_TOTPOP','sum')).reset_index();save(accounting,'common_cohort_population_accounting.csv')
    save(origins.groupby(['component_id','finite_route_to_candidate'],dropna=False).agg(tracts=('GEOID','size'),population=('E_TOTPOP','sum')).reset_index(),'demand_directed_reachability_by_component.csv')
    assert len(origins)==2325 and origins.GEOID.is_unique
    missing=origins.loc[origins.E_TOTPOP.gt(0)&origins.rank_unavailable];assert len(missing)==11 and missing.E_TOTPOP.sum()==10895
    assert origins.loc[origins.GEOID.eq('36047033600'),'E_TOTPOP'].iloc[0]==5269
    assert all(sha(root/r.path)==r.sha256 for r in protected.itertuples())
    save(protected,'protected_inputs_verified_after.csv')
    # Source CSV provenance was never established by approving a projected QA CRS.
    checks=[{'check':'protected_inputs_unchanged','status':'PASS','count':len(protected)},
      {'check':'accepted_valid_park_geometries','status':'PASS','count':len(pg)},
      {'check':'fourteen_approved_repairs_applied','status':'PASS','count':len(REPAIRS)},
      {'check':'assigned_origins_inside_largest_polygon_and_le250m','status':'PASS' if origins.loc[origins.origin_status.eq('ASSIGNED'),'inside_largest_polygon'].all() and origins.pos_to_origin_m.dropna().le(250).all() else 'FAIL','count':int(origins.origin_status.eq('ASSIGNED').sum())},
      {'check':'all_required_principal_tracts_assigned_and_reachable','status':'FAIL' if len(unresolved) else 'PASS','count':len(unresolved)},
      {'check':'missing_rank_common_cohort_accounting','status':'PASS','count':11},
      {'check':'candidate_geometry_filter_and_validated_crossings','status':'PASS' if len(candidates) and candidates.geometry.is_valid.all() else 'FAIL','count':len(candidates)},
      {'check':'source_csv_crs_provenance','status':'PENDING','count':2},
      {'check':'unquantified_origin_acceptability_refinement','status':'PENDING','count':1}]
    qa=pd.DataFrame(checks);save(qa,'pre_matrix_quality_summary.csv');ready=qa.status.eq('PASS').all()
    origin_gdf=gpd.GeoDataFrame(origins,geometry=originpoints,crs=32618)
    origin_gdf.to_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_tract_origin_audit',driver='GPKG')
    pg.to_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry',driver='GPKG')
    cp.to_file(out/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='routable_property_crossing_proxies',driver='GPKG')
    # Maps show assigned network nodes; point-on-surface locations mark unresolved cases.
    background=tg.dissolve(by='BoroName');maps=[]
    def draw(name,title,points,color):
        fig,ax=plt.subplots(figsize=(9,9));background.plot(ax=ax,color='#f0f2f4',edgecolor='#9aa2aa',linewidth=.5)
        if len(points):points.plot(ax=ax,color=color,markersize=8)
        ax.set_title(title);ax.set_axis_off();ax.set_aspect('equal');fig.text(.02,.015,'PROVISIONAL midterm inputs | EPSG:32618 | OSM proxies are not official entrances',fontsize=8)
        fig.savefig(out/'maps'/name,dpi=150,bbox_inches='tight');plt.close(fig);maps.append((name,title))
    draw('demand_origins.png','Assigned principal-cohort origins (global QA gates pending)',origin_gdf.loc[origins.principal_model_eligible],'#246a8c')
    draw('routable_candidates.png',f'Routable >=1-acre properties: {len(candidates)}',candidates.representative_point(),'#168673')
    draw('no_proxy_candidates.png','Attribute-eligible properties without validated crossings',pg.loc[pg.attribute_eligible & ~pg.preliminary_candidate_routable].representative_point(),'#b83e54')
    draw('origin_corrections_over_100m.png','Origin corrections >100 m (POS displacement or node change)',origin_gdf.loc[origins.GEOID.isin(corrections.GEOID)],'#ca6a16')
    exc=origins.principal_cohort_by_population_svi & ~origins.principal_model_eligible
    draw('unresolved_connectivity.png','Principal-cohort QA exceptions and Sea Gate (point-on-surface)',gpd.GeoSeries([pospoints[i] for i in np.flatnonzero(exc)],crs=32618),'#a82c5b')
    gallery='<html><meta charset="utf-8"><title>Midterm integration QA</title><style>body{font:16px sans-serif;max-width:1050px;margin:30px auto}img{width:100%}</style><h1>Provisional midterm spatial integration</h1><p>Read implementation_report.md and pre-matrix QA before using these inputs.</p>'
    for name,title in maps:gallery+=f'<h2>{html.escape(title)}</h2><img src="maps/{name}">'
    (out/'map_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    summary={'recorded_date':'2026-10-25','status':'READY_FOR_PRELIMINARY_MODELING' if ready else 'BLOCKED_BEFORE_MATRIX',
      'total_tracts':len(origins),'positive_population_svi_cohort':int(origins.principal_cohort_by_population_svi.sum()),
      'currently_assigned_reachable_principal_tracts':int(origins.principal_model_eligible.sum()),
      'currently_assigned_reachable_population':int(origins.loc[origins.principal_model_eligible,'E_TOTPOP'].sum()),
      'material_unresolved_tracts':len(unresolved),'material_unresolved_population':int(unresolved.E_TOTPOP.sum()),
      'attribute_eligible_properties':int(pg.attribute_eligible.sum()),'no_proxy_attribute_eligible_properties':int((pg.attribute_eligible & ~pg.preliminary_candidate_routable).sum()),
      'routable_candidates':len(candidates),'validated_candidate_proxies':len(cp),'primary_directed_arcs':len(arcs),'primary_weak_components':len(ds),
      'missing_rank_population':10895,'sea_gate_population':5269,'matrix_created':False,'matrix_dimensions':None,'finite_matrix_cells':None,'nonfinite_matrix_cells':None,
      'approved_repairs_applied':14,'origin_corrections_over_100m':len(corrections),'no_source_changes':True,'optimization_run':False}
    # Matrix construction is strictly gated. No incomplete matrix is labeled analysis-ready.
    if ready:raise RuntimeError('All gates unexpectedly passed: implement separately verified matrix job before marking ready')
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    report=f'''# Midterm spatial integration — provisional, 2026-10-25

Status: **BLOCKED BEFORE MATRIX**. No optimization, commit or push occurred.

The approved primary routing policy is implemented in a separate graph. Frozen inputs remain byte-identical. Conservative routing remains a separate sensitivity reference. Edge costs retain frozen lengths in meters. This does not certify physical/public access where OSM is incomplete.

## Results

{json.dumps(summary,indent=2)}

Currently assigned/reachable counts are diagnostic, **not an approved reduced modeling cohort**. Additional unresolved demand was retained and blocks the matrix. Missing-rank 10,895 residents are excluded from both principal models; Sea Gate's 5,269 residents remain explicitly held, without a claim of physical unreachability. The unmatched tract is retained without imputation. Zero-population tracts remain in the integrated audit.

## Implementation and limitations

- Proposal commitment: shortest walking-network distance, one property identity, population/SVI comparison; no p-median performed.
- Approved implementation: primary >=1 total-property acre, 0.5/2 sensitivity tables; source categories mapped explicitly. Triangle/Plaza and Sitting Area/Triangle/Mall are ambiguous and remain review, not guessed from names. Non-DPR/private joint jurisdiction and specialized/conflicting subcategories remain review. See the full applied lookup and property audit.
- Approved repairs: the 14 existing proposed WKT geometries were adopted only in the new analysis field, with project-lead visual acceptance recorded. Original geometry is retained alongside it.
- Primary restrictions: explicit foot no/private, general no/private without same-source pedestrian override, and locked nodes excluded. Customer/destination general access, conditional access and gates without prohibition retained and flagged. Pedestrian-specific unknown/limited access and unhandled directional restrictions held. No override crosses source ways. Segment-local node restrictions use original source membership and <=0.05m alignment, preserving the established QA logic. Self-loop barrier localization remains conservative. Review detailed arc and source-way evidence for exact counts.
- Crossing extraction: rerun only spatial integration against accepted analysis geometry and primary view; reused transverse/shared-node, highway, grade-separation and nearby-node QA. All valid proxies are retained. Roads/mixed ways remain review. No arbitrary boundary or centroid entrances are created. Directed approach flags prevent approach over deleted arcs. Matrix costs, once authorized gates pass, must include proportional same-edge offsets, not merely endpoint distances.
- Origins: candidate-independent search was completed before candidate filtering. Nodes must have retained arcs, lie in the largest polygon and be <=250m from its point-on-surface. Indoor/level-only step representations are avoided. Minimal trivial-component interpretation is <=2 nodes; >2, >10, >50, >100 diagnostics are published without choosing a threshold based on reachable candidates. This quantitative interpretation is an implementation refinement requiring resolution, not a claim that every small component is unsuitable.
- Source CSV CRS remains inferred longitude/latitude as in existing artifacts. Approved EPSG:32618 working QA does not establish source provenance. No new downloads or source cleaning were performed.

## Required before the matrix

Resolve every row in `tables/material_unresolved_principal_demand.csv` ({len(unresolved)} tracts; {int(unresolved.E_TOTPOP.sum()):,} residents) without silent exclusion or target-aware snapping. Settle the numerical/structural definition of acceptable origin components using the candidate-independent sensitivity table. Verify source-CSV CRS provenance or explicitly accept the documented source-CRS assumption for the midterm. Re-run all gates. Only then compute tract x GISPROPNUM distances, retaining infinity for disconnected pairs and reporting finite/nonfinite counts. Each demand must reach at least one candidate; it need not reach every candidate across disconnected NYC geography.

## Evidence

`tables/pre_matrix_quality_summary.csv` is the gate register. `tables/integrated_tract_origin_and_cohort_audit.csv` retains all 2,325 tracts and original node assignments. `tables/common_cohort_population_accounting.csv` accounts by reason and borough. Property, proxy, restriction, component, displacement and exceptions tables accompany the self-contained `map_gallery.html`. `midterm_spatial_inputs_PROVISIONAL.gpkg` contains analysis geometry, tract origin audits and validated candidate proxies. `routing_view/primary_walk.graphml.gz` is derived; its sidecar configuration describes policy. No final core tables are published while material gates remain unresolved.
'''
    (out/'implementation_report.md').write_text(report,encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)
