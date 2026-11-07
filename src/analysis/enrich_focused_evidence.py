"""Supplement map-specific node tags and original-component source-way evidence."""
from pathlib import Path
import argparse,json,sqlite3,sys,ast,collections
import pandas as pd,numpy as np,geopandas as gpd,shapely
from pyproj import Transformer
sys.path.insert(0,str(Path(__file__).parent))
from approach_a_spatial_qa import elements
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();root=a.root;out=a.out
art=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));net=root/art['preferred_network_gpkg'];core=root/art['core_directory'];d=pd.read_csv(out/'tables/all_44_origin_investigations.csv',dtype={'GEOID':str});props=pd.read_csv(out/'tables/12_property_proxy_validation.csv')
with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:
    nodes=pd.read_sql_query('select osmid,x,y from nodes',c);pairs=c.execute('select u,v from edges').fetchall()
parents={int(n):int(n) for n in nodes.osmid};sizes={int(n):1 for n in nodes.osmid}
def find(n):
    while parents[n]!=n:parents[n]=parents[parents[n]];n=parents[n]
    return n
for u,v in pairs:
    x,y=find(u),find(v)
    if x!=y:
        if sizes[x]<sizes[y]:x,y=y,x
        parents[y]=x;sizes[x]+=sizes[y]
del pairs
mins={}
for n in parents:r=find(n);mins[r]=min(n,mins.get(r,n))
component={n:mins[find(n)] for n in parents};nodes['component_id']=nodes.osmid.map(component);target=set(d.original_component_id);selected_nodes=nodes.loc[nodes.component_id.isin(target)];ids=','.join(str(int(n)) for n in selected_nodes.osmid)
with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:
    erows=pd.read_sql_query('select u,v,key,osmid,length,highway,name,foot,access,bridge,tunnel,layer from edges where u in ('+ids+')',c)
erows['original_component_id']=erows.u.map(component);erows.to_csv(out/'tables/original_component_arc_details_44_origins.csv',index=False)
way_components=collections.defaultdict(set)
for r in erows.itertuples():
    s=str(r.osmid);wids=ast.literal_eval(s) if s.startswith('[') else [int(s)]
    for w in wids:way_components[int(w)].add(r.original_component_id)
p=pd.read_csv(core/'parks_attributes_clean.csv');pg=gpd.GeoDataFrame(p[['park_property_id']],geometry=shapely.from_wkt(p.multipolygon),crs=4326).to_crs(32618);extents={}
for pid in props.park_property_id:
    g=pg.loc[pg.park_property_id.eq(pid)].geometry.iloc[0];b=g.bounds;pad=max(50,min(250,max(b[2]-b[0],b[3]-b[1])*.15));extents[pid]=(b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad)
trans=Transformer.from_crs(4326,32618,always_xy=True);evidence=[];ways=[]
for el in elements(net.parent/'source_response.json'):
    ts=el.get('tags',{})
    if el['type']=='node' and any(k in ts for k in ['barrier','entrance','access','foot','locked','access:conditional','foot:conditional']):
        x,y=trans.transform(el['lon'],el['lat'])
        for pid,b in extents.items():
            if b[0]<=x<=b[2] and b[1]<=y<=b[3]:evidence.append({'park_property_id':pid,'osm_node_id':el['id'],'longitude':el['lon'],'latitude':el['lat'],'tags':json.dumps(ts,sort_keys=True)})
    elif el['type']=='way' and el['id'] in way_components:
        for cid in way_components[el['id']]:ways.append({'original_component_id':cid,'osm_way_id':el['id'],'highway':ts.get('highway'),'footway':ts.get('footway'),'name':ts.get('name'),'indoor':ts.get('indoor'),'level':ts.get('level'),'foot':ts.get('foot'),'access':ts.get('access'),'layer':ts.get('layer'),'all_frozen_tags':json.dumps(ts,sort_keys=True)})
pd.DataFrame(evidence,columns=['park_property_id','osm_node_id','longitude','latitude','tags']).to_csv(out/'tables/12_property_map_node_tag_evidence.csv',index=False);pd.DataFrame(ways).to_csv(out/'tables/original_component_source_way_tags_44_origins.csv',index=False)
# Short spatial gaps are probes only; this does not create a connection or establish same-grade crossing.
nodesg=gpd.GeoDataFrame(nodes,geometry=gpd.points_from_xy(nodes.x,nodes.y),crs=4326).to_crs(32618);baselinepass=set(pd.read_csv(root/'outputs/approach_a_spatial_qa_2026-10-19/tables/ALL_boundary_intersections_PROVISIONAL.csv').query("status == 'PROVISIONAL_QA_PASS'").component_id.dropna().astype('int64'));public=nodesg.loc[nodesg.component_id.isin(baselinepass)].reset_index(drop=True);tree=shapely.STRtree(public.geometry.to_numpy());gaps=[]
for cid in sorted(target):
    own=nodesg.loc[nodesg.component_id.eq(cid)].reset_index(drop=True);pairs,dist=tree.query_nearest(own.geometry.to_numpy(),return_distance=True,all_matches=False);i=int(np.argmin(dist));oi=int(pairs[0,i]);pi=int(pairs[1,i]);w=pd.DataFrame(ways);cw=w.loc[w.original_component_id.eq(cid)];gaps.append({'original_component_id':cid,'component_nodes':len(own),'minimum_node_to_node_gap_to_baseline_proxy_component_m':float(dist[i]),'component_gap_node':int(own.osmid.iloc[oi]),'other_component_node':int(public.osmid.iloc[pi]),'other_component_id':int(public.component_id.iloc[pi]),'source_highways':';'.join(sorted(cw.highway.dropna().unique())),'has_indoor_or_level_tags':bool(cw.indoor.notna().any() or cw.level.notna().any()),'connector_validated':False,'limitation':'Euclidean node gap; may cross walls, buildings, water or grade. Target-aware diagnostic, never a default origin rule.'})
pd.DataFrame(gaps).to_csv(out/'tables/component_geometry_and_source_context.csv',index=False)
new=pd.read_csv(out/'tables/newly_unreachable_after_restrictions.csv',dtype={'GEOID':str});policy=pd.read_csv(out/'tables/directed_arc_restriction_adjudication.csv');reasons=[]
for r in new.itertuples():
    incident=policy.loc[policy.u.eq(int(r.nearest_node))|policy.v.eq(int(r.nearest_node))];reasons.append({'GEOID':r.GEOID,'population':r.E_TOTPOP,'borough':r.borough,'origin_node':int(r.nearest_node),'derived_component_size':r.derived_component_size,'incident_adjudication':json.dumps(incident.derived_state.value_counts().to_dict()),'incident_restriction_evidence':' | '.join(incident.evidence.dropna().unique()),'interpretation':'Fixed node loses retained public routing/access coverage; does not demonstrate resident isolation. Review representation and policy.'})
pd.DataFrame(reasons).to_csv(out/'tables/newly_unreachable_incident_restriction_diagnosis.csv',index=False)
print('Component source ways',len(ways),'property node evidence rows',len(evidence),'new exceptions',len(reasons))
