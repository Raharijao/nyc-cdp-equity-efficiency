"""Approved midterm integration: derived primary routing view; frozen inputs untouched."""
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
    nodes=read_gpkg(net,'nodes',['osmid']);nodegeom=dict(zip(nodes.osmid,nodes.geometry));nodeindex=nodes.set_index('osmid');edges=read_gpkg(net,'edges',['u','v','key','osmid','length','highway','foot','access','bridge','tunnel','layer'],'u < v');edgetree=shapely.STRtree(edges.geometry.to_numpy());nodetree=shapely.STRtree(nodes.geometry.to_numpy())
    ways={};special_nodes={};special_xy={}
    for el in elements(net.parent/'source_response.json'):
        ts=el.get('tags',{})
        if el['type']=='node' and any(k in ts for k in ['barrier','entrance','access','foot','locked','access:conditional','foot:conditional']):
            special_nodes[el['id']]=ts;special_xy[el['id']]=(el['lon'],el['lat'])
        elif el['type']=='way':ways[el['id']]={'tags':ts,'nodes':el.get('nodes',[])}
    positive={'yes','designated','permissive'}
    def decide(ts,node=False):
        foot=ts.get('foot','').lower();access=ts.get('access','').lower()
        if node and ts.get('locked')=='yes':return 'EXCLUDE','locked_node'
        if foot in {'no','private'}:return 'EXCLUDE','explicit_foot_'+foot
        if foot and foot not in positive:return 'AMBIGUOUS_HOLD','pedestrian_specific_'+foot
        if access in {'no','private'} and foot not in positive:return 'EXCLUDE','general_access_'+access
        if ts.get('oneway:foot') not in [None,'no','0','false'] or any(k in ts for k in ['foot:forward','foot:backward']):return 'AMBIGUOUS_HOLD','directional_pedestrian_tags_require_resolution'
        conditional=any(k.startswith(('foot:','access:')) and k.endswith('conditional') for k in ts)
        if conditional:return 'KEEP_FLAG','conditional_without_unconditional_prohibition'
        if foot in positive:return ('KEEP_OVERRIDE' if access and access not in positive else 'KEEP'),'explicit_foot_'+foot
        if access in {'customers','destination'}:return 'KEEP_FLAG','general_access_'+access
        if access and access not in positive:return 'AMBIGUOUS_HOLD','unclassified_general_access_'+access
        if node and ts.get('barrier') in ['gate','lift_gate','swing_gate','kissing_gate','stile','turnstile']:
            return 'KEEP_FLAG','gate_without_explicit_prohibition_not_tagged_locked'
        if node and ts.get('barrier') in ['fence','wall','block','retaining_wall','hedge']:return 'AMBIGUOUS_HOLD','physical_barrier_passability_unverified'
        return 'KEEP','no_explicit_pedestrian_restriction'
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
        state='EXCLUDE' if any(x[0]=='EXCLUDE' for x in results) else ('AMBIGUOUS_HOLD' if any(x[0]=='AMBIGUOUS_HOLD' for x in results) else ('KEEP_FLAG' if any(x[0]=='KEEP_FLAG' for x in results) else ('KEEP_OVERRIDE' if any(x[2] for x in results) else 'KEEP')))
        reasons=';'.join(x[1] for x in results if x[0] not in ['KEEP'])
        cache[s]=(state,reasons,any(x[2] for x in results));return cache[s]
    # A barrier elsewhere on a long source way must not remove unrelated simplified segments.
    trans=Transformer.from_crs(4326,32618,always_xy=True)
    badnodes={n:(*decide(ts,True),shapely.Point(*trans.transform(*special_xy[n]))) for n,ts in special_nodes.items() if decide(ts,True)[0] in ['EXCLUDE','AMBIGUOUS_HOLD','KEEP_FLAG']}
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
            elif ns=='AMBIGUOUS_HOLD' and state!='EXCLUDE':state='AMBIGUOUS_HOLD'
            elif ns=='KEEP_FLAG' and state in ['KEEP','KEEP_OVERRIDE','KEEP_FLAG']:state='KEEP_FLAG'
            reasons.append(f'node:{n}:{nr}');node_effects.append({'u':int(er.u),'v':int(er.v),'key':int(er.key),'osm_node':n,'node_state':ns,'reason':nr,'distance_to_frozen_edge_m':er.geometry.distance(pt),'source_tags':json.dumps(special_nodes[n],sort_keys=True)})
        result=(state,';'.join(reasons),over);physical[(int(er.u),int(er.v),ids,round(er.length,6))]=result;physical_rows.setdefault((int(er.u),int(er.v),ids),[]).append((er.length,result));edge_states.append(state)
    save(pd.DataFrame(node_effects,columns=['u','v','key','osm_node','node_state','reason','distance_to_frozen_edge_m','source_tags']),'barrier_node_effects_on_actual_edge_segments.csv')
    edges['policy_state']=edge_states;edges['derived_keep']=edges.policy_state.isin(['KEEP','KEEP_OVERRIDE','KEEP_FLAG'])
    def arc_policy(u,v,l,osmid):
        ids=ids_for(osmid);a,b=min(u,v),max(u,v)
        if a==b:
            result=edgepolicy(osmid)
            if result[0] in ['KEEP','KEEP_OVERRIDE','KEEP_FLAG'] and any(way_badnodes.get(i) for i in ids):return 'AMBIGUOUS_HOLD','NONNEGATIVE_SELF_LOOP_BARRIER_LOCALIZATION_NOT_USED_FOR_ROUTING',result[2]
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
            if state in ['KEEP','KEEP_OVERRIDE','KEEP_FLAG']:
                if not G.has_edge(u,v) or l<G[u][v]['length']:G.add_edge(u,v,length=l)
                arcs.append((u,v,k,l,str(osmid),state))
            if oldflag(f,ac) or state not in ['KEEP']:
                policyrows.append({'u':u,'v':v,'key':k,'length_m':l,'osm_way_ids':osmid,'simplified_foot':f,'simplified_access':ac,'original_review_group':oldflag(f,ac),'exact_simplified_foot_private':f=='private','derived_state':state,'evidence':reason,'override_somewhere':over})
    save(pd.DataFrame(policyrows),'directed_arc_restriction_adjudication.csv');save(pd.DataFrame([{'derived_state':s,'directed_arcs':n,'prior_11880_review_group_arcs':restricted_counts[s]} for s,n in counts.items()]),'restriction_policy_counts.csv')
    print('Primary restriction policy',dict(counts),'review group',dict(restricted_counts),flush=True)
    def compmap(graph,kind='weak'):
        cs=list(nx.weakly_connected_components(graph)) if graph.is_directed() else list(nx.connected_components(graph));mapping={n:cid for c in cs for cid in [min(c)] for n in c};sizes={min(c):len(c) for c in cs};return mapping,sizes
    bc,bs=compmap(B);dc,ds=compmap(G);assert len(bs)==3216
    strong=list(nx.strongly_connected_components(G));sc={n:cid for c in strong for cid in [min(c)] for n in c};ss={min(c):len(c) for c in strong}
    save(pd.DataFrame([{'component_id':k,'nodes':v,'kind':'weak'} for k,v in ds.items()]+[{'component_id':min(c),'nodes':len(c),'kind':'strong'} for c in strong]),'derived_component_sizes.csv')
    from midterm_integration import integrate
    integrate(root,out,locals())
if __name__=='__main__':main()
