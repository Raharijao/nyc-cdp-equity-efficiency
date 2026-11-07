"""Read-only focused exception evidence; no cleaning, origin promotion or matrix."""
from pathlib import Path
import ast,collections,json,math,sqlite3,pickle
import pandas as pd,numpy as np,geopandas as gpd,shapely,networkx as nx
from approach_a_spatial_qa import read_gpkg,elements,sha,tags

OUT=Path('outputs/final_prematrix_review_2026-10-25')
BASE=Path('outputs/midterm_integration_2026-10-25')
def main():
    out=OUT;out.mkdir(exist_ok=True,parents=True)
    for s in ['tables','maps','evidence']:(out/s).mkdir(exist_ok=True)
    def save(df,name):df.to_csv(out/'tables'/name,index=False,lineterminator='\n')
    protected=pd.read_csv(BASE/'tables/protected_inputs_verified_after.csv')
    for r in protected.itertuples():assert sha(Path(r.path))==r.sha256
    baselinefiles={p.as_posix():sha(p) for p in BASE.rglob('*') if p.is_file()}
    (out/'evidence/accepted_baseline_checksums.json').write_text(json.dumps(baselinefiles,indent=2))
    art=json.loads(Path('docs/current_artifacts.json').read_text());net=Path(art['preferred_network_gpkg']);core=Path(art['core_directory'])
    o=pd.read_csv(BASE/'tables/integrated_tract_origin_and_cohort_audit.csv',dtype={'GEOID':str,'origin_node':'Int64','original_nearest_node':'Int64'})
    focus=pd.read_csv(BASE/'tables/material_unresolved_principal_demand.csv',dtype={'GEOID':str,'origin_node':'Int64','original_nearest_node':'Int64'})
    t=pd.read_csv(core/'tract_svi_join.csv',dtype={'GEOID':str});tg=gpd.GeoDataFrame(t[['GEOID','NTAName','BoroName']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618).set_index('GEOID')
    pg=gpd.read_file(BASE/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry');cand=pg.loc[pg.preliminary_candidate_routable].copy()
    cp=gpd.read_file(BASE/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='routable_property_crossing_proxies')
    print('Read existing frozen mirror, primary arc adjudication and tags',flush=True)
    nodes=read_gpkg(net,'nodes',['osmid']);nodegeom=dict(zip(nodes.osmid,nodes.geometry));ntree=shapely.STRtree(nodes.geometry.to_numpy())
    edges=read_gpkg(net,'edges',['u','v','key','osmid','length','highway','foot','access'],'u < v')
    policy=pd.read_csv(BASE/'tables/directed_arc_restriction_adjudication.csv');polmap={(r.u,r.v,r.key):(r.derived_state,r.evidence) for r in policy.itertuples()}
    excluded={k for k,v in polmap.items() if v[0] in ['EXCLUDE','AMBIGUOUS_HOLD']}
    G=nx.DiGraph();G.add_nodes_from(nodes.osmid);B=nx.Graph();B.add_nodes_from(nodes.osmid)
    with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as con:
        for u,v,k in con.execute('select u,v,key from edges'):
            B.add_edge(u,v)
            if (u,v,k) not in excluded:G.add_edge(u,v)
    comps=list(nx.weakly_connected_components(G));cm={n:cid for ns in comps for cid in [min(ns)] for n in ns};sizes={min(ns):len(ns) for ns in comps}
    bc={n:cid for ns in nx.connected_components(B) for cid in [min(ns)] for n in ns}
    anchors=set()
    for r in cp.itertuples():
        if r.can_approach_from_u:anchors.add(int(r.anchor_u))
        if r.can_approach_from_v:anchors.add(int(r.anchor_v))
    reach=set(anchors);q=collections.deque(anchors)
    while q:
        for u in G.predecessors(q.popleft()):
            if u not in reach:reach.add(u);q.append(u)
    baseanchorcomponents={bc[n] for n in anchors}
    ways={};special=[]
    for el in elements(net.parent/'source_response.json'):
        ts=el.get('tags',{})
        if el['type']=='way':ways[el['id']]=ts
        elif el['type']=='node' and any(k in ts for k in ['barrier','entrance','locked','access','foot','crossing','level','indoor']):special.append({'node_id':el['id'],'tags':json.dumps(ts,sort_keys=True),'geometry':shapely.Point(el['lon'],el['lat'])})
    ev=gpd.GeoDataFrame(special,crs=4326).to_crs(32618)
    def ids(v):
        s=str(v);return ast.literal_eval(s) if s.startswith('[') else [int(s)]
    ordinary=set();edges['retained']=[(r.u,r.v,r.key) not in excluded for r in edges.itertuples()];edges['component_id']=edges.u.map(cm)
    edge_sem=[];waysrows=[]
    roads={'residential','living_street','unclassified','tertiary','secondary','primary','trunk','service','road','tertiary_link','secondary_link','primary_link'}
    for r in edges.itertuples():
        ts=[ways[int(w)] for w in ids(r.osmid)];hw={x.get('highway','') for x in ts}
        indoor=any(x.get('indoor')=='yes' or (x.get('highway')=='steps' and 'level' in x) for x in ts)
        if r.retained and not indoor:ordinary.update([r.u,r.v])
        road=bool(hw&roads);frag=all(x.get('highway')=='steps' or x.get('footway')=='crossing' or x.get('indoor')=='yes' or x.get('service') in ['driveway','parking_aisle'] for x in ts)
        edge_sem.append((road,frag,indoor))
    edges[['has_street_way','all_fragment_tags','has_indoor_or_level_steps']]=pd.DataFrame(edge_sem,index=edges.index)
    nodes['component_id']=nodes.osmid.map(cm);nodes['component_nodes']=nodes.component_id.map(sizes);nodes['ordinary_incident']=nodes.osmid.isin(ordinary)
    nodes['active']=[G.degree(int(n))>0 for n in nodes.osmid];nodes['acceptable_baseline']=nodes.active & nodes.ordinary_incident & nodes.component_nodes.gt(2)
    nodes['x']=nodes.geometry.x;nodes['y']=nodes.geometry.y
    stats=nodes.groupby('component_id').agg(nodes=('osmid','size'),xmin=('x','min'),xmax=('x','max'),ymin=('y','min'),ymax=('y','max')).reset_index()
    stats['bbox_diagonal_m']=np.hypot(stats.xmax-stats.xmin,stats.ymax-stats.ymin)
    er=edges.loc[edges.retained].groupby('component_id').agg(physical_nonloop_edges=('u','size'),physical_nonloop_length_m=('length','sum'),street_edges=('has_street_way','sum'),fragment_tag_edges=('all_fragment_tags','sum'),indoor_or_level_edges=('has_indoor_or_level_steps','sum')).reset_index()
    stats=stats.merge(er,how='left',on='component_id').fillna(0);stats['fragment_edge_share']=stats.fragment_tag_edges/stats.physical_nonloop_edges.replace(0,np.nan)
    save(stats,'primary_component_structural_distribution.csv')
    statsix=stats.set_index('component_id');attempts=[];nearrows=[];records=[];cutrows=[];focuseids=set()
    print('Investigate each exception without changing assigned nodes',flush=True)
    for r in focus.itertuples():
        geom=tg.loc[r.GEOID].geometry;big=max(geom.geoms,key=lambda g:g.area) if geom.geom_type=='MultiPolygon' else geom;pos=big.representative_point()
        inside=nodes.iloc[ntree.query(big,predicate='covers')].copy();inside['search_m']=inside.geometry.distance(pos);inside=inside.sort_values(['search_m','osmid'])
        chosen=int(r.origin_node) if pd.notna(r.origin_node) else int(r.original_nearest_node);cid=cm[chosen]
        possible=inside.loc[inside.acceptable_baseline];nearest=possible.iloc[0] if len(possible) else None
        include=set(inside.head(6).osmid)|{chosen,int(r.original_nearest_node)}
        if nearest is not None:include.add(int(nearest.osmid))
        prevsens=pd.read_csv(BASE/'tables/origin_component_threshold_sensitivity_NO_CANDIDATE_INPUT.csv',dtype={'GEOID':str,'node':'Int64'})
        include.update(prevsens.loc[prevsens.GEOID.eq(r.GEOID),'node'].dropna().astype('int64'))
        for n in sorted(include):
            nr=nodes.loc[nodes.osmid.eq(n)].iloc[0]
            attempts.append({'GEOID':r.GEOID,'node':n,'node_x_32618':nr.geometry.x,'node_y_32618':nr.geometry.y,'inside_largest_polygon':big.covers(nr.geometry),'pos_distance_m':pos.distance(nr.geometry),'primary_component_id':cm[n],'primary_component_nodes':sizes[cm[n]],'acceptable_under_baseline':bool(nr.acceptable_baseline),'within_250m':pos.distance(nr.geometry)<=250,'baseline_selected':pd.notna(r.origin_node) and n==r.origin_node,'original_nearest':n==r.original_nearest_node,'post_selection_reaches_candidate':n in reach})
        di=cand.geometry.distance(pos);nearestparks=cand.loc[di.nsmallest(3).index]
        for rank,pr in enumerate(nearestparks.itertuples(),1):
            px=cp.loc[cp.park_property_id.eq(pr.park_property_id)];anchorids=set(px.anchor_u.astype('int64'))|set(px.anchor_v.astype('int64'));proxycs={cm[n] for n in anchorids}
            nearrows.append({'GEOID':r.GEOID,'rank':rank,'park_property_id':pr.park_property_id,'name':pr.display_name,'borough':pr.borough,'pos_to_property_m_GEOMETRIC':di.loc[pr.Index],'pos_to_nearest_validated_proxy_m_GEOMETRIC':float(px.geometry.distance(pos).min()),'proxy_component_ids':';'.join(map(str,sorted(proxycs))),'shares_attempt_component':cid in proxycs,'attempt_node_has_directed_route_to_property':any(nx.has_path(G,chosen,a) for a in anchorids) if cid in proxycs else False})
        cuts=edges.loc[~edges.retained & ((edges.u.map(cm).eq(cid))|(edges.v.map(cm).eq(cid))) & edges.u.map(cm).ne(edges.v.map(cm))]
        for cr in cuts.itertuples():
            st,reason=polmap.get((cr.u,cr.v,cr.key),('UNKNOWN',''))
            cutrows.append({'GEOID':r.GEOID,'u':cr.u,'v':cr.v,'key':cr.key,'source_ways':cr.osmid,'primary_state':st,'evidence':reason,'other_component':cm[cr.v] if cm[cr.u]==cid else cm[cr.u]})
        relevant=edges.loc[edges.component_id.eq(cid)&edges.retained]
        focuseids.update(int(w) for val in relevant.osmid for w in ids(val))
        statsrow=statsix.loc[cid].to_dict()
        rec={'GEOID':r.GEOID,'borough':r.borough,'NTAName':tg.loc[r.GEOID].NTAName,'E_TOTPOP':r.E_TOTPOP,'RPL_THEMES':r.RPL_THEMES,'SVI_status':'VALID_NY_STATE_RANK' if pd.notna(r.RPL_THEMES) else 'MISSING','conceptual_x_32618':pos.x,'conceptual_y_32618':pos.y,'baseline_status':r.origin_status,'selected_node':int(r.origin_node) if pd.notna(r.origin_node) else None,'original_nearest_node':int(r.original_nearest_node),'selected_or_attempt_node':chosen,'attempt_x_32618':nodegeom[chosen].x,'attempt_y_32618':nodegeom[chosen].y,'attempt_pos_distance_m':pos.distance(nodegeom[chosen]),'attempt_inside_largest_polygon':big.covers(nodegeom[chosen]),'primary_component_id':cid,'primary_component_size':sizes[cm[chosen]],'frozen_component_id':bc[chosen],'frozen_component_reaches_same_primary_candidates':bc[chosen] in baseanchorcomponents,'deleted_connecting_edges':len(cuts),'nearest_baseline_acceptable_node_in_largest_polygon':int(nearest.osmid) if nearest is not None else None,'nearest_baseline_acceptable_distance_m':float(nearest.search_m) if nearest is not None else None,'nearest_routable_properties':';'.join(nearestparks.park_property_id),'within_250m_active_nodes':int((inside.active&inside.search_m.le(250)).sum()),'within_250m_acceptable_nodes':int((inside.acceptable_baseline&inside.search_m.le(250)).sum()),**statsrow}
        records.append(rec)
    save(pd.DataFrame(records),'12_exception_detailed_evidence.csv');save(pd.DataFrame(attempts),'origin_attempted_nodes.csv');save(pd.DataFrame(nearrows),'nearest_routable_properties.csv');save(pd.DataFrame(cutrows),'restriction_cut_edges_at_exception_components.csv')
    save(pd.DataFrame([{'osm_way_id':w,'source_tags':json.dumps(ways[w],sort_keys=True)} for w in sorted(focuseids)]),'exception_component_source_way_tags.csv')
    # Analysis cache is local derived evidence, never a replacement source graph.
    with (out/'evidence/review_context.pkl').open('wb') as f:pickle.dump({'nodes':nodes,'edges':edges,'G':G,'B':B,'cm':cm,'bc':bc,'sizes':sizes,'reach':reach,'stats':stats,'o':o,'focus':focus,'tg':tg,'pg':pg,'cand':cand,'cp':cp,'ev':ev,'records':records,'attempts':attempts,'nearrows':nearrows,'ways':ways,'nodegeom':nodegeom},f,pickle.HIGHEST_PROTOCOL)
    print(pd.DataFrame(records)[['GEOID','primary_component_size','physical_nonloop_length_m','bbox_diagonal_m','street_edges','fragment_tag_edges','frozen_component_reaches_same_primary_candidates','deleted_connecting_edges','nearest_baseline_acceptable_distance_m']].to_string(index=False),flush=True)
if __name__=='__main__':main()
