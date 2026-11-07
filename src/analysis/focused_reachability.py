"""Focused provisional reachability investigation; no cleaning, source rebuild, or optimization."""
from pathlib import Path
import argparse,ast,collections,gzip,hashlib,html,json,math,sqlite3,shutil,sys
from xml.sax.saxutils import escape
import numpy as np,pandas as pd,geopandas as gpd,shapely,networkx as nx
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pyproj import Transformer
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

def tag(v):
    if v is None or str(v).lower() in {'','nan','none','null'}:return set()
    s=str(v)
    return {str(x).lower() for x in ast.literal_eval(s)} if s.startswith('[') else {s.lower()}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();root=a.root;out=a.out
    for sub in ['tables','maps/unreachable_tracts','maps/property_validation','maps/geometry_repairs','routing_view']: (out/sub).mkdir(parents=True,exist_ok=True)
    def save(df,name):df.to_csv(out/'tables'/name,index=False,lineterminator='\n')
    # Reuse the previous QA helper only for read-only decoding of the fixed GeoPackage and response.
    sys.path.insert(0,str(Path(__file__).parent));from approach_a_spatial_qa import read_gpkg,elements
    art=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));core=root/art['core_directory'];net=root/art['preferred_network_gpkg'];prior=root/'outputs/approach_a_spatial_qa_2026-10-19'
    protected=pd.read_csv(prior/'tables/immutable_input_verification.csv')
    for r in protected.itertuples():assert sha(root/r.path)==r.sha256
    save(protected,'protected_input_checksums.csv')
    t=pd.read_csv(core/'tract_svi_join.csv',dtype={'GEOID':str});p=pd.read_csv(core/'parks_attributes_clean.csv',dtype={'park_property_id':str})
    tracts=gpd.GeoDataFrame(t[['GEOID','NTAName']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618);parks=gpd.GeoDataFrame(p[['park_property_id','display_name','TYPECATEGORY','BOROUGH','acres_reported']].copy(),geometry=shapely.from_wkt(p.multipolygon),crs=4326).to_crs(32618);shapely.prepare(parks.geometry.to_numpy())
    origins=pd.read_csv(prior/'tables/origin_connectivity_QA_SUPERSET_ALL_TRACTS.csv',dtype={'GEOID':str});lc=origins.loc[origins.method.eq('largest_component_point_on_surface')].copy().reset_index(drop=True);focus=lc.loc[~lc.has_any_QA_superset_access_in_component].copy();assert len(focus)==44 and focus.E_TOTPOP.gt(0).sum()==32 and focus.E_TOTPOP.sum()==135912
    og=gpd.read_file(prior/'provisional_spatial_qa.gpkg',layer='diagnostic_origin_comparison');og['GEOID']=og.GEOID.astype(str);lcp=og.loc[og.method.eq('largest_component_point_on_surface')].set_index('GEOID').geometry
    cross=gpd.read_file(prior/'provisional_spatial_qa.gpkg',layer='boundary_crossing_diagnostics');passes=cross.loc[cross.status.eq('PROVISIONAL_QA_PASS')].copy();coverage=pd.read_csv(prior/'tables/property_access_coverage_QA_SUPERSET.csv').set_index('park_property_id')
    print('Read frozen graph and source-way restriction evidence',flush=True)
    nodes=read_gpkg(net,'nodes',['osmid']);nodegeom=dict(zip(nodes.osmid,nodes.geometry));nodeindex=nodes.set_index('osmid');edges=read_gpkg(net,'edges',['u','v','key','osmid','length','highway','foot','access'],'u < v');edgetree=shapely.STRtree(edges.geometry.to_numpy());nodetree=shapely.STRtree(nodes.geometry.to_numpy())
    ways={};special_nodes={};special_xy={}
    for el in elements(net.parent/'source_response.json'):
        ts=el.get('tags',{})
        if el['type']=='node' and any(k in ts for k in ['barrier','entrance','access','foot','locked','access:conditional','foot:conditional']):
            special_nodes[el['id']]=ts;special_xy[el['id']]=(el['lon'],el['lat'])
        elif el['type']=='way':ways[el['id']]={'tags':ts,'nodes':el.get('nodes',[])}
    positive={'yes','designated','permissive'};denied={'no','private','customers','permit','delivery','agricultural','forestry','use_sidepath','destination'}
    def decide(ts,node=False):
        foot=ts.get('foot','').lower();access=ts.get('access','').lower()
        conditional=any(k.startswith(('foot:','access:')) and (k.endswith('conditional') or k in ['foot:forward','foot:backward']) for k in ts) or ts.get('oneway:foot') not in [None,'no','0','false']
        if node and ts.get('locked')=='yes':return 'EXCLUDE','locked_node'
        if conditional:return 'AMBIGUOUS_HOLD','conditional_or_directional_pedestrian_access_unresolved'
        if foot=='destination':return 'AMBIGUOUS_HOLD','foot_destination_not_unrestricted_through_access'
        if foot in denied:return 'EXCLUDE','explicit_foot_'+foot
        if foot in positive:return 'KEEP_OVERRIDE' if access and access not in positive else 'KEEP','explicit_foot_'+foot
        if foot:return 'AMBIGUOUS_HOLD','unrecognized_foot_'+foot
        if access=='destination':return 'AMBIGUOUS_HOLD','access_destination_requires_destination_specific_policy'
        if access in denied:return 'EXCLUDE','general_access_'+access+'_without_foot_override'
        if access and access not in positive:return 'AMBIGUOUS_HOLD','unrecognized_access_'+access
        if node and ts.get('barrier') in ['bollard','cycle_barrier','kerb']:return 'KEEP','pedestrian_passable_barrier_type_no_explicit_restriction'
        if node and ts.get('barrier') in ['fence','wall','block','retaining_wall','hedge']:return 'AMBIGUOUS_HOLD','physical_barrier_passability_unverified'
        if node and ts.get('barrier') in ['gate','lift_gate','swing_gate','kissing_gate','stile','turnstile']:return 'AMBIGUOUS_HOLD','gate_without_explicit_pedestrian_permission'
        return 'KEEP','no_explicit_pedestrian_restriction_in_frozen_tags'
    way_policy={};wayrows=[]
    for wid,w in ways.items():
        state,reason=decide(w['tags']);evidence=[f'way:{wid}:{reason}'];override=state=='KEEP_OVERRIDE'
        way_policy[wid]=(state,';'.join(evidence),override)
        if state not in ['KEEP'] or w['tags'].get('access') or w['tags'].get('foot'):
            wayrows.append({'osm_way_id':wid,'state':state,'reason':';'.join(evidence),'foot':w['tags'].get('foot'),'access':w['tags'].get('access'),'source_tags':json.dumps(w['tags'],sort_keys=True)})
    save(pd.DataFrame(wayrows),'source_way_restriction_adjudication.csv')
    cache={}
    def edgepolicy(osmid):
        s=str(osmid)
        if s in cache:return cache[s]
        ids=ast.literal_eval(s) if s.startswith('[') else [int(s)];results=[way_policy.get(int(i),('AMBIGUOUS_HOLD','SOURCE_WAY_NOT_FOUND',False)) for i in ids]
        state='EXCLUDE' if any(x[0]=='EXCLUDE' for x in results) else ('AMBIGUOUS_HOLD' if any(x[0]=='AMBIGUOUS_HOLD' for x in results) else ('KEEP_OVERRIDE' if any(x[2] for x in results) else 'KEEP'))
        reasons=';'.join(x[1] for x in results if x[0] not in ['KEEP'])
        cache[s]=(state,reasons,any(x[2] for x in results));return cache[s]
    # A barrier elsewhere on a long source way must not remove unrelated simplified segments.
    trans=Transformer.from_crs(4326,32618,always_xy=True)
    badnodes={n:(*decide(ts,True),shapely.Point(*trans.transform(*special_xy[n]))) for n,ts in special_nodes.items() if decide(ts,True)[0] in ['EXCLUDE','AMBIGUOUS_HOLD']}
    way_badnodes={wid:[n for n in w['nodes'] if n in badnodes] for wid,w in ways.items()};physical={};physical_rows={};node_effects=[]
    def ids_for(s):
        s=str(s);return tuple(sorted(int(x) for x in ast.literal_eval(s))) if s.startswith('[') else (int(s),)
    edge_states=[]
    for er in edges.itertuples():
        state,reason,over=edgepolicy(er.osmid);ids=ids_for(er.osmid);reasons=[reason] if reason else []
        candidates={n for wid in ids for n in way_badnodes.get(wid,[])}
        for n in candidates:
            ns,nr,pt=badnodes[n]
            if er.geometry.distance(pt)>.05:continue
            if ns=='EXCLUDE':state='EXCLUDE'
            elif state!='EXCLUDE':state='AMBIGUOUS_HOLD'
            reasons.append(f'node:{n}:{nr}');node_effects.append({'u':int(er.u),'v':int(er.v),'key':int(er.key),'osm_node':n,'node_state':ns,'reason':nr,'distance_to_frozen_edge_m':er.geometry.distance(pt),'source_tags':json.dumps(special_nodes[n],sort_keys=True)})
        result=(state,';'.join(reasons),over);physical[(int(er.u),int(er.v),ids,round(er.length,6))]=result;physical_rows.setdefault((int(er.u),int(er.v),ids),[]).append((er.length,result));edge_states.append(state)
    save(pd.DataFrame(node_effects,columns=['u','v','key','osm_node','node_state','reason','distance_to_frozen_edge_m','source_tags']),'barrier_node_effects_on_actual_edge_segments.csv')
    edges['policy_state']=edge_states;edges['derived_keep']=edges.policy_state.isin(['KEEP','KEEP_OVERRIDE'])
    def arc_policy(u,v,l,osmid):
        ids=ids_for(osmid);a,b=min(u,v),max(u,v)
        if a==b:
            result=edgepolicy(osmid)
            if result[0] in ['KEEP','KEEP_OVERRIDE'] and any(way_badnodes.get(i) for i in ids):return 'AMBIGUOUS_HOLD','NONNEGATIVE_SELF_LOOP_BARRIER_LOCALIZATION_NOT_USED_FOR_ROUTING',result[2]
            return result
        key=(a,b,ids,round(l,6))
        if key in physical:return physical[key]
        candidates=physical_rows.get((a,b,ids),[])
        if candidates:
            closest=min(candidates,key=lambda x:abs(x[0]-l))
            if abs(closest[0]-l)<1e-6:return closest[1]
        return 'AMBIGUOUS_HOLD','NO_MATCHING_FROZEN_PHYSICAL_EDGE',False
    G=nx.DiGraph();G.add_nodes_from(nodes.osmid);B=nx.Graph();B.add_nodes_from(nodes.osmid);policyrows=[];counts=collections.Counter();restricted_counts=collections.Counter();arcs=[]
    # The original 11,880-arc review group is retained as a distinct audit denominator.
    def oldflag(f,a):return bool(tag(f)&{'no','private','customers','permit','use_sidepath'} or tag(a)&{'no','private','customers','permit','delivery','agricultural','forestry'})
    with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:
        for u,v,k,l,osmid,f,ac in c.execute('select u,v,key,length,osmid,foot,access from edges'):
            state,reason,over=arc_policy(u,v,l,osmid);counts[state]+=1;B.add_edge(u,v)
            if oldflag(f,ac):restricted_counts[state]+=1
            if state in ['KEEP','KEEP_OVERRIDE']:
                if not G.has_edge(u,v) or l<G[u][v]['length']:G.add_edge(u,v,length=l)
                arcs.append((u,v,k,l,str(osmid),state))
            if oldflag(f,ac) or state not in ['KEEP']:
                policyrows.append({'u':u,'v':v,'key':k,'length_m':l,'osm_way_ids':osmid,'simplified_foot':f,'simplified_access':ac,'original_review_group':oldflag(f,ac),'exact_simplified_foot_private':f=='private','derived_state':state,'evidence':reason,'override_somewhere':over})
    save(pd.DataFrame(policyrows),'directed_arc_restriction_adjudication.csv');save(pd.DataFrame([{'derived_state':s,'directed_arcs':n,'prior_11880_review_group_arcs':restricted_counts[s]} for s,n in counts.items()]),'restriction_policy_counts.csv')
    print('Restriction policy',dict(counts),'review group',dict(restricted_counts),flush=True)
    def compmap(graph,kind='weak'):
        cs=list(nx.weakly_connected_components(graph)) if graph.is_directed() else list(nx.connected_components(graph));mapping={n:cid for c in cs for cid in [min(c)] for n in c};sizes={min(c):len(c) for c in cs};return mapping,sizes
    bc,bs=compmap(B);dc,ds=compmap(G);assert len(bs)==3216
    strong=list(nx.strongly_connected_components(G));sc={n:cid for c in strong for cid in [min(c)] for n in c};ss={min(c):len(c) for c in strong}
    save(pd.DataFrame([{'component_id':k,'nodes':v,'kind':'weak'} for k,v in ds.items()]+[{'component_id':min(c),'nodes':len(c),'kind':'strong'} for c in strong]),'derived_component_sizes.csv')
    # Every proxy retains only anchors on its exact original edge if that edge survives.
    kept_edge={(int(r.u),int(r.v),int(r.key)) for r in edges.loc[edges.derived_keep].itertuples()}
    passes['survives_derived_view']=[(int(r.u),int(r.v),int(r.key)) in kept_edge for r in passes.itertuples()];dp=passes.loc[passes.survives_derived_view].copy();save(passes.drop(columns='geometry'),'existing_proxy_survival_under_restrictions.csv')
    # Separate extraction-correction sensitivity: no new geometric intersection, only corrected modal precedence.
    exactstates={(int(r.u),int(r.v),int(r.key)):r.policy_state for r in edges.itertuples()}
    recover=cross.loc[cross.reasons.fillna('').eq('RESTRICTED_ACCESS')&~cross.status.eq('PROVISIONAL_QA_PASS')].copy()
    recover=recover.loc[[exactstates.get((int(r.u),int(r.v),int(r.key)))=='KEEP_OVERRIDE' for r in recover.itertuples()]].copy()
    recover['recovery_basis']='Existing transverse/shared-node screen; sole failure was general restriction; same-source-way foot override and edge-local node checks pass. PROVISIONAL, not official entrance.'
    save(recover.drop(columns='geometry'),'source_override_recovered_crossings_PROVISIONAL.csv')
    # Reverse reachability proves actual directed node -> at least one accepted anchor reachability.
    anchors=set(dp.anchor_u.astype('int64'))|set(dp.anchor_v.astype('int64'));reach=set(anchors);queue=collections.deque(anchors)
    while queue:
        v=queue.popleft()
        for u in G.predecessors(v):
            if u not in reach:reach.add(u);queue.append(u)
    baseline_components=set(passes.component_id.astype('int64'));baseline_reach={n for n,cid in bc.items() if cid in baseline_components}
    corrected_reach=set(reach);queue=collections.deque(set(recover.anchor_u.astype('int64'))|set(recover.anchor_v.astype('int64')))
    corrected_reach.update(queue)
    while queue:
        v=queue.popleft()
        for u in G.predecessors(v):
            if u not in corrected_reach:corrected_reach.add(u);queue.append(u)
    lc['derived_reaches_any_existing_proxy']=lc.nearest_node.astype('int64').isin(reach);lc['derived_plus_override_correction_reaches_proxy']=lc.nearest_node.astype('int64').isin(corrected_reach);lc['derived_component']=[dc[int(n)] for n in lc.nearest_node];lc['derived_component_size']=[ds[dc[int(n)]] for n in lc.nearest_node];lc['derived_strong_component']=[sc[int(n)] for n in lc.nearest_node];save(lc,'all_2325_origin_reachability_before_after.csv');save(lc.loc[lc.has_any_QA_superset_access_in_component&~lc.derived_reaches_any_existing_proxy],'newly_unreachable_after_restrictions.csv')
    # Save the derived routing graph as compressed GraphML; every original node retained, no new edge.
    path=out/'routing_view/provisional_restricted_walk.graphml.gz'
    with gzip.open(path,'wt',encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?><graphml xmlns="http://graphml.graphdrawing.org/xmlns"><key id="x" for="node" attr.name="x" attr.type="double"/><key id="y" for="node" attr.name="y" attr.type="double"/><key id="l" for="edge" attr.name="length" attr.type="double"/><key id="k" for="edge" attr.name="original_key" attr.type="int"/><key id="w" for="edge" attr.name="original_osm_way_ids" attr.type="string"/><graph id="PROVISIONAL_RESTRICTED_VIEW" edgedefault="directed">')
        lonlat=nodes.to_crs(4326)
        for r in lonlat.itertuples():f.write(f'<node id="{int(r.osmid)}"><data key="x">{r.geometry.x}</data><data key="y">{r.geometry.y}</data></node>')
        for i,(u,v,k,l,w,state) in enumerate(arcs):f.write(f'<edge id="{i}" source="{u}" target="{v}"><data key="l">{l}</data><data key="k">{k}</data><data key="w">{escape(w)}</data></edge>')
        f.write('</graph></graphml>')
    del arcs
    print('Investigate 44 origins, with all alternatives kept diagnostic',flush=True)
    nodes['baseline_component']=nodes.osmid.map(bc);nodes['derived_component']=nodes.osmid.map(dc);nodes['reaches_proxy']=nodes.osmid.isin(reach);nodes['baseline_reaches_proxy']=nodes.osmid.isin(baseline_reach)
    publicnodes=nodes.loc[nodes.reaches_proxy].copy();ptree=shapely.STRtree(publicnodes.geometry.to_numpy());records=[];nearestrows=[];park_distance={}
    cent=origins.loc[origins.method.eq('centroid')].set_index('GEOID');focus=focus.sort_values(['E_TOTPOP','GEOID'],ascending=[False,True],na_position='last')
    for r in focus.itertuples():
        pt=lcp.loc[r.GEOID];poly=tracts.loc[tracts.GEOID.eq(r.GEOID)].geometry.iloc[0];parts=list(poly.geoms) if poly.geom_type=='MultiPolygon' else [poly];big=max(parts,key=lambda x:x.area);nid=int(r.nearest_node);cid=bc[nid];component_nodes=nodes.loc[nodes.baseline_component.eq(cid)];dists=parks.geometry.distance(pt);nearidx=dists.sort_values().index[:3];park_distance[r.GEOID]=nearidx.to_list()
        for rank,pi in enumerate(nearidx,1):
            pr=parks.iloc[pi];nearestrows.append({'GEOID':r.GEOID,'rank':rank,'park_property_id':pr.park_property_id,'name':pr.display_name,'TYPECATEGORY':pr.TYPECATEGORY,'total_property_acres':pr.acres_reported,'point_to_property_m_DIAGNOSTIC':dists.iloc[pi],'original_geometry_valid':pr.geometry.is_valid,'prior_passing_proxies':coverage.loc[pr.park_property_id,'PROVISIONAL_QA_PASS'],'origin_inside_property':pr.geometry.covers(pt),'eligibility':'UNAPPROVED_PROPERTY_SUPERSET'})
        nearpublic=publicnodes.iloc[int(ptree.nearest(pt))];candidates=nodetree.query(big,predicate='contains');inside=nodes.iloc[candidates];inside=inside.loc[inside.reaches_proxy];alt=None
        if len(inside):
            dd=inside.geometry.distance(pt);alt=inside.loc[dd.idxmin()]
        ownparts=component_nodes.geometry.to_numpy();nearestcomp=parks.geometry.distance(shapely.MultiPoint(ownparts));closeparkidx=nearestcomp.nsmallest(3).index
        intersections=cross.loc[cross.component_id.eq(cid)];insidepark=[]
        for pi in nearidx:
            pr=parks.iloc[pi]
            if any(pr.geometry.covers(x) for x in ownparts):insidepark.append(pr.park_property_id)
        centroid_reach=int(cent.loc[r.GEOID,'nearest_node']) in reach
        # Classifications are evidence-ranked hypotheses; physical connector validation is never inferred.
        if alt is not None and (pt.distance(alt.geometry)<=250 or centroid_reach):
            cause='inappropriate origin-to-network snapping';confidence='LIKELY_REPRESENTATION_ISSUE';reason='An existing node in the same largest tract polygon reaches a surviving proxy; its straight displacement is diagnostic, not an approved connector.'
        elif len(intersections) or insidepark:
            cause='missing Parks access proxies';confidence='LIKELY_OR_UNRESOLVED';reason='Original component intersects/contains Parks linework or nodes but has no passing crossing; inspect extraction/tag/boundary evidence before changing access.'
        elif alt is not None:
            cause='inappropriate origin-to-network snapping';confidence='PLAUSIBLE_LONG_ALTERNATIVE_REVIEW';reason='Same largest tract polygon contains reachable network nodes, but the alternative is long; representativeness and actual pedestrian connection remain unverified.'
        elif r.E_TOTPOP==0 and 'Island' in tracts.loc[tracts.GEOID.eq(r.GEOID),'NTAName'].iloc[0] and min(nearestcomp)>100:
            cause='genuine disconnected pedestrian geography';confidence='MAPPED_ISLAND_SEPARATION_NOT_FIELD_PROOF';reason='Island tract component has no mapped walking connection to a Parks proxy; source properties may also omit federal/state island facilities. Zero-population example only.'
        elif not component_nodes.osmid.isin(reach).any() and all(G.degree(int(n))==0 for n in component_nodes.osmid):
            cause='graph directionality or access restriction';confidence='TAG_EVIDENCE_RESTRICTION';reason='Original origin component has no retained incident arc under the provisional restriction policy; no access proof follows from proximity.'
        elif min(nearestcomp)>500:
            cause='candidate-site coverage gap';confidence='UNAPPROVED_SUPERSET_ONLY';reason='No nearby inventoried Parks property overlaps the origin component; candidate eligibility remains unapproved.'
        else:
            cause='other unresolved cause';confidence='UNRESOLVED';reason='Available topology and geometry do not establish a pedestrian connector or genuine inaccessibility.'
        rankstatus='VALID_RANK' if pd.notna(r.RPL_THEMES) and 0<=r.RPL_THEMES<=1 else ('RANK_UNAVAILABLE_POPULATED' if r.E_TOTPOP>0 else 'ZERO_POPULATION_RANK_UNAVAILABLE')
        records.append({'GEOID':r.GEOID,'borough':r.borough,'population':r.E_TOTPOP,'SVI_RPL_THEMES':r.RPL_THEMES,'SVI_status':rankstatus,'NTAName':tracts.loc[tracts.GEOID.eq(r.GEOID),'NTAName'].iloc[0],'original_component_id':cid,'original_component_nodes':len(component_nodes),'origin_node':nid,'original_snap_m':r.snap_m,'derived_component_id':dc[nid],'derived_component_nodes':ds[dc[nid]],'derived_reaches_proxy':nid in reach,'component_intersection_diagnostic_records':len(intersections),'component_nodes_inside_nearby_properties':';'.join(insidepark),'centroid_node_reaches_derived_proxy':centroid_reach,'nearest_reachable_node':int(nearpublic.osmid),'nearest_reachable_node_displacement_m':pt.distance(nearpublic.geometry),'same_largest_part_alternative_node':int(alt.osmid) if alt is not None else None,'same_largest_part_alternative_displacement_m':pt.distance(alt.geometry) if alt is not None else None,'nearest_properties':';'.join(parks.park_property_id.iloc[nearidx]),'primary_likely_cause':cause,'confidence':confidence,'reason':reason,'genuine_unreachability_of_residents_proven':False,'origin_replaced':False,'alternative_connector_validated':False})
    detail=pd.DataFrame(records);save(detail,'all_44_origin_investigations.csv');save(pd.DataFrame(nearestrows),'nearest_three_properties_per_unreachable_origin.csv');save(detail.loc[detail.population.gt(0)],'32_populated_origin_investigations_PRIORITY.csv')
    for cols,name in [(['primary_likely_cause'],'affected_population_by_likely_cause.csv'),(['borough'],'affected_population_by_borough.csv'),(['borough','primary_likely_cause'],'affected_population_by_borough_and_cause.csv')]:save(detail.groupby(cols,dropna=False).agg(tracts=('GEOID','size'),populated_tracts=('population',lambda x:x.gt(0).sum()),known_population=('population','sum')).reset_index(),name)
    detail.to_json(out/'origin_investigations.json',orient='records',indent=2)
    print(detail.groupby('primary_likely_cause').population.agg(['size','sum']).to_string(),flush=True)
    # Compare existing ten successful routes, retaining the exact original proxies and origin nodes.
    previous=pd.read_csv(prior/'tables/sample_routes_and_no_path_cases.csv',dtype={'GEOID':str});routecomp=[]
    for r in previous.itertuples():
        ps=dp.loc[dp.park_property_id.eq(r.park_property_id)];start=int(r.origin_node);cost=None
        if start in reach and len(ps):
            dist=nx.single_source_dijkstra_path_length(G,start,weight='length');vals=[]
            for pr in ps.itertuples():
                for anchor,offset in [(int(pr.anchor_u),pr.anchor_u_offset_m),(int(pr.anchor_v),pr.anchor_v_offset_m)]:
                    if anchor in dist:vals.append(dist[anchor]+offset)
            if vals:cost=min(vals)
        if cost is not None and pd.notna(r.multi_access_distance_m):assert cost>=r.multi_access_distance_m-1e-6
        routecomp.append({'sample_id':r.sample_id,'GEOID':r.GEOID,'park_property_id':r.park_property_id,'baseline_cost_m':r.multi_access_distance_m,'derived_cost_m':cost,'derived_status':'PATH_FOUND' if cost is not None else 'NO_PATH_OR_NO_SURVIVING_PROXY','change_m':cost-r.multi_access_distance_m if cost is not None and pd.notna(r.multi_access_distance_m) else None})
    save(pd.DataFrame(routecomp),'sample_route_before_after_restrictions.csv')
    print('Render 44 origin evidence maps',flush=True)
    def local_edges(extent):return edges.iloc[edgetree.query(extent,predicate='intersects')]
    def tidy(ax):ax.set_aspect('equal');ax.tick_params(labelsize=6);ax.ticklabel_format(axis='both',style='plain',useOffset=False);ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4))
    def finish(fig,path,note):fig.text(.02,.015,note,fontsize=8);fig.savefig(out/path,dpi=130,bbox_inches='tight');plt.close(fig)
    for i,r in enumerate(detail.itertuples()):
        pt=lcp.loc[r.GEOID];nid=int(r.origin_node);poly=tracts.loc[tracts.GEOID.eq(r.GEOID)];nearest=parks.iloc[park_distance[r.GEOID]];alt=nodegeom[int(r.same_largest_part_alternative_node)] if pd.notna(r.same_largest_part_alternative_node) else nodegeom[int(r.nearest_reachable_node)]
        radius=max(350,min(1500,pt.distance(alt)+150));extent=shapely.box(pt.x-radius,pt.y-radius,pt.x+radius,pt.y+radius);local=local_edges(extent);fig,axs=plt.subplots(1,2,figsize=(14,6))
        for ax in axs:
            local.plot(ax=ax,color='#c5cbd0',linewidth=.6);local.loc[~local.derived_keep].plot(ax=ax,color='#d68b38',linewidth=.9);poly.boundary.plot(ax=ax,color='#666f78',linewidth=1);nearest.boundary.plot(ax=ax,color='#36964c',linewidth=1)
            local.loc[local.u.map(bc).eq(int(r.original_component_id))].plot(ax=ax,color='#b32f63',linewidth=2)
            ax.scatter([pt.x],[pt.y],s=45,color='#1d68a2',marker='o',zorder=7);old=nodegeom[nid];ax.scatter([old.x],[old.y],s=45,color='#b32f63',marker='x',zorder=8);ax.scatter([alt.x],[alt.y],s=45,color='#14876d',marker='^',zorder=8)
            ax.plot([pt.x,old.x],[pt.y,old.y],color='#b32f63',linestyle=':',lw=.9);tidy(ax)
        axs[0].set_xlim(extent.bounds[0],extent.bounds[2]);axs[0].set_ylim(extent.bounds[1],extent.bounds[3]);axs[0].set_title('Local geography: property boundaries and frozen paths',fontsize=10)
        z=max(100,min(350,pt.distance(alt)+40));axs[1].set_xlim(pt.x-z,pt.x+z);axs[1].set_ylim(pt.y-z,pt.y+z);axs[1].set_title('Origin / disconnected node / diagnostic reachable alternative',fontsize=10)
        fig.suptitle(f'{r.GEOID} | {r.borough} | population {r.population:,.0f} | {r.primary_likely_cause}',fontsize=11)
        finish(fig,f'maps/unreachable_tracts/{r.GEOID}.png','Blue circle: origin; magenta X/lines: original component; green triangle: UNVALIDATED alternative; orange: removed/held edge. No new connector.')
        if (i+1)%10==0:print('Origin maps',i+1,flush=True)
    # Twelve deliberately problematic properties across all five boroughs, prioritizing missing proxies.
    near=pd.DataFrame(nearestrows);pool=near.merge(parks.drop(columns='geometry'),on='park_property_id').drop_duplicates('park_property_id');selected=[]
    for b in ['B','M','Q','R','X']:
        choices=pool.loc[pool.BOROUGH.eq(b)&pool.prior_passing_proxies.eq(0)].sort_values(['point_to_property_m_DIAGNOSTIC','park_property_id'])
        chosen=choices.park_property_id.head(2).tolist()
        if len(chosen)<2:chosen.extend(pool.loc[pool.BOROUGH.eq(b)&~pool.park_property_id.isin(chosen)].sort_values(['prior_passing_proxies','point_to_property_m_DIAGNOSTIC']).park_property_id.head(2-len(chosen)).tolist())
        selected.extend(chosen)
    extra_recover=[x for x in recover.park_property_id.unique() if x not in selected and x in set(parks.park_property_id)]
    selected.extend(extra_recover[:12-len(selected)])
    more=pool.loc[~pool.park_property_id.isin(selected)].sort_values(['prior_passing_proxies','point_to_property_m_DIAGNOSTIC','park_property_id']);selected.extend(more.park_property_id.head(12-len(selected)).tolist());assert len(set(selected))==12
    propertyreview=[]
    repairs=pd.read_csv(core/'parks_geometry_repair_review.csv',dtype={'park_property_id':str})
    evid_nodes=gpd.GeoDataFrame({'osm_node_id':list(special_xy)},geometry=[shapely.Point(special_xy[n]) for n in special_xy],crs=4326).to_crs(32618);evtree=shapely.STRtree(evid_nodes.geometry.to_numpy())
    for pid in selected:
        pr=parks.loc[parks.park_property_id.eq(pid)].iloc[0];geom=pr.geometry;bounds=geom.bounds;pad=max(50,min(250,max(bounds[2]-bounds[0],bounds[3]-bounds[1])*.15));extent=shapely.box(bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad);local=local_edges(extent);ci=cross.loc[cross.park_property_id.eq(pid)];pi=passes.loc[passes.park_property_id.eq(pid)];inside=local.loc[local.geometry.map(lambda x:geom.covers(x))];near_nodes=nodes.iloc[nodetree.query(geom.buffer(20),predicate='intersects')];ev=evid_nodes.iloc[evtree.query(extent,predicate='intersects')];reasoncounts=ci.reasons.fillna('PASS').value_counts().to_dict()
        if not geom.is_valid:diagnosis='INVALID_ORIGINAL_GEOMETRY_HELD_OUT; repair pending, not extraction failure proven'
        elif len(pi):diagnosis='HAS_BASELINE_PROXY; inspect survival/access policy rather than fabricate access'
        elif len(ci):diagnosis='CROSSINGS_FOUND_BUT_SCREENED_OUT; inspect road/touch/grade/barrier reasons'
        elif len(inside):diagnosis='MAPPED_INTERIOR_PATHS_WITHOUT_EXACT_BOUNDARY_CROSSING; clipping/digitization/component coverage requires review'
        elif len(near_nodes):diagnosis='NETWORK_NEAR_PROPERTY_BUT_NO_BOUNDARY_CROSSING; geometry alone cannot establish an entrance'
        else:diagnosis='NO_MAPPED_LOCAL_ACCESS_EVIDENCE; genuine inaccessibility NOT established'
        propertyreview.append({'park_property_id':pid,'name':pr.display_name,'borough_code':pr.BOROUGH,'geometry_valid':geom.is_valid,'baseline_crossing_records':len(ci),'baseline_passing_proxies':len(pi),'surviving_proxies':int(pi.survives_derived_view.sum()),'source_override_recovered_proxies':int(recover.park_property_id.eq(pid).sum()),'whole_edge_geometries_inside_property':len(inside),'nodes_within_property_or_20m':len(near_nodes),'barrier_access_evidence_nodes_in_map_extent':len(ev),'screen_reason_counts':json.dumps(reasoncounts),'diagnosis':diagnosis,'arbitrary_access_created':False,'candidate_eligibility':'PENDING'})
        fig,axs=plt.subplots(1,2,figsize=(14,6))
        for ax in axs:
            local.plot(ax=ax,color='#aeb9c2',linewidth=.7);local.loc[~local.derived_keep].plot(ax=ax,color='#d47d32',linewidth=1);gpd.GeoSeries([geom],crs=32618).boundary.plot(ax=ax,color='#238546',linewidth=1.3)
            if len(ci):ci.plot(ax=ax,color=[{'PROVISIONAL_QA_PASS':'#128a75','REVIEW':'#d29b2c','REJECT':'#bd2d58'}[x] for x in ci.status],markersize=14)
            if len(ev):ev.plot(ax=ax,color='#6d3d92',marker='x',markersize=15)
            ax.set_xlim(extent.bounds[0],extent.bounds[2]);ax.set_ylim(extent.bounds[1],extent.bounds[3]);tidy(ax)
        near_nodes.plot(ax=axs[1],color='#245e91',markersize=9);rr=repairs.loc[repairs.park_property_id.eq(pid)]
        if len(rr):gpd.GeoSeries(shapely.from_wkt(rr.proposed_wkt),crs=4326).to_crs(32618).boundary.plot(ax=axs[1],color='#db7e20',linestyle='--',linewidth=1)
        axs[0].set_title('Original property + exact intersection diagnostics',fontsize=10);axs[1].set_title('Existing graph nodes + frozen barrier/access-tag evidence',fontsize=10);fig.suptitle(f'{pid}: {pr.display_name}\n{diagnosis}',fontsize=10)
        finish(fig,f'maps/property_validation/{pid}.png','Green: original boundary / passing proxy; amber: review/removed edge; pink: reject; purple X: access/barrier evidence (not necessarily obstruction). Dashed repair, if shown, NOT accepted.')
    save(pd.DataFrame(propertyreview),'12_property_proxy_validation.csv')
    # Retain all source node-tag evidence used in these maps in a compact auditable table.
    relevant=set()
    for r in detail.itertuples():
        pt=lcp.loc[r.GEOID];relevant.update(evid_nodes.iloc[evtree.query(pt.buffer(400),predicate='intersects')].osm_node_id)
    save(pd.DataFrame([{'osm_node_id':n,'tags':json.dumps(special_nodes[n],sort_keys=True)} for n in sorted(relevant)]),'local_access_barrier_tag_evidence.csv')
    for file in (prior/'maps/geometry_repairs').glob('*.png'):shutil.copy2(file,out/'maps/geometry_repairs'/file.name)
    for file in ['park_geometry_review_DECISIONS_PENDING.csv','geometry_repair_source_and_proposal.csv','origin_comparison_ALL_TRACTS_PROVISIONAL.csv','origin_exceptions.csv','sample_routes_and_no_path_cases.csv','graph_component_sizes.csv','graph_borough_coverage.csv','eleven_populated_missing_rank_tracts.csv','unmatched_tract_36085990100.csv']:shutil.copy2(prior/'tables'/file,out/'tables'/('prior_'+file))
    shutil.copy2(prior/'maps/origin_comparison_detail.png',out/'maps/origin_outlier_comparison.png')
    for r in protected.itertuples():assert sha(root/r.path)==r.sha256
    summary={'status':'PROVISIONAL_FOCUSED_INVESTIGATION','original_unreachable_tracts':44,'original_unreachable_populated_tracts':32,'original_affected_known_population':135912,'baseline_weak_components':len(bs),'derived_weak_components':len(ds),'derived_strong_components':len(ss),'retained_directed_arcs':sum(v for k,v in counts.items() if k in ['KEEP','KEEP_OVERRIDE']),'arc_states':dict(counts),'prior_11880_review_group_states':dict(restricted_counts),'baseline_passed_proxy_records':len(passes),'surviving_proxy_records':len(dp),'derived_unreachable_all_tracts':int((~lc.derived_reaches_any_existing_proxy).sum()),'derived_unreachable_populated_tracts':int((~lc.derived_reaches_any_existing_proxy&lc.E_TOTPOP.gt(0)).sum()),'derived_unreachable_known_population':float(lc.loc[~lc.derived_reaches_any_existing_proxy,'E_TOTPOP'].sum()),'original_44_resolved_by_edge_removal':int(detail.derived_reaches_proxy.sum()),'confirmed_genuinely_unreachable_residents':'NOT_ESTABLISHED; no positive-population physical-isolation claim proven','cause_aggregations_are_hypotheses':True,'property_maps':len(selected),'original_input_checksums_preserved':len(protected),'no_origins_replaced':True,'no_new_graph_connections':True,'candidate_filter_approved':False,'final_matrix_ready':False,'working_crs':'EPSG:32618; source WKT EPSG:4326 interpretation remains provisional'}
    (out/'diagnostic_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
