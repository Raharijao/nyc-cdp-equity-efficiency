import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python_packages'))
import osmnx as ox, networkx as nx, geopandas as gpd
import json, datetime, platform, hashlib, importlib.metadata, math
OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
OUT.mkdir(parents=True,exist_ok=True)
ox.settings.cache_folder=str(OUT/'source_cache')
ox.settings.logs_folder=str(OUT/'logs')
ox.settings.log_file=True
ox.settings.log_console=True
ox.settings.requests_timeout=300
ox.settings.useful_tags_way=list(dict.fromkeys(ox.settings.useful_tags_way+['foot','sidewalk','crossing','access','bridge','tunnel','layer']))
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
print('START',start,flush=True)
boundary=ox.geocode_to_gdf('New York City, New York, USA')
boundary.to_file(OUT/'study_boundary.geojson',driver='GeoJSON')
supplement_filter='["highway"="cycleway"]["foot"~"^(yes|designated|permissive)$"]["access"!~"private"]["area"!~"yes"]'
download_original=ox._overpass._download_overpass_network
def download_with_pedestrian_cycleways(polygon,network_type,custom_filter):
    yield from download_original(polygon,network_type,None)
    yield json.loads((OUT/'source_cache/pedestrian_cycleways_supplement.json').read_text(encoding='utf-8'))
ox._overpass._download_overpass_network=download_with_pedestrian_cycleways
G=ox.graph_from_polygon(boundary.geometry.iloc[0],network_type='walk',simplify=True,retain_all=True,truncate_by_edge=True)
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
base=f'nyc_walk_{stamp}'
ox.save_graphml(G,OUT/(base+'.graphml'))
ox.save_graph_geopackage(G,OUT/(base+'.gpkg'),directed=True)
print('SAVED',len(G),G.number_of_edges(),flush=True)
H=ox.load_graphml(OUT/(base+'.graphml'))
assert len(H)==len(G) and H.number_of_edges()==G.number_of_edges()
nodes,edges=ox.graph_to_gdfs(H)
components=sorted(nx.weakly_connected_components(H),key=len,reverse=True)
boroughs={}
for name in ['Manhattan','Brooklyn','Queens','Bronx','Staten Island']:
    b=ox.geocode_to_gdf(f'{name}, New York City, New York, USA')
    b.to_file(OUT/(name.replace(' ','_')+'_boundary.geojson'),driver='GeoJSON')
    mask=nodes.geometry.intersects(b.geometry.iloc[0])
    boroughs[name]={'nodes':int(mask.sum()),'boundary_osm_id':str(b.iloc[0].get('osm_id'))}
    assert mask.sum()>1000, (name,mask.sum())
checks={}
for label,term in [('Brooklyn Bridge','Brooklyn Bridge'),('Manhattan Bridge','Manhattan Bridge'),('Williamsburg Bridge','Williamsburg Bridge'),('Queensboro Bridge','Queensboro'),('High Bridge','High Bridge'),('Broadway Bridge','Broadway Bridge')]:
    selected=[(u,v,k) for u,v,k,d in H.edges(keys=True,data=True) if term.lower() in str(d.get('name','')).lower()]
    checks[label]={'directed_edges':len(selected),'components':sorted(set(next(i for i,c in enumerate(components) if u in c) for u,v,k in selected))}
bad=sum(not math.isfinite(float(d.get('length',float('nan')))) or float(d.get('length',-1))<0 for _,_,d in H.edges(data=True))
assert bad==0
layers=gpd.list_layers(OUT/(base+'.gpkg')).to_dict('records')
metadata={'dataset':'OpenStreetMap NYC pedestrian network','source':'OpenStreetMap contributors','license':'ODbL 1.0 https://www.openstreetmap.org/copyright','extraction_started_utc':start,'extraction_completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'boundary':boundary.drop(columns='geometry').to_dict('records'),'method':'geocode_to_gdf NYC, then graph_from_polygon; equivalent boundary-based extraction to graph_from_place','settings':{'network_type':'walk','simplify':True,'retain_all':True,'truncate_by_edge':True,'overpass_url':ox.settings.overpass_url,'overpass_settings':ox.settings.overpass_settings,'useful_tags_way':ox.settings.useful_tags_way},'software':{p:importlib.metadata.version(p) for p in ['osmnx','networkx','geopandas','shapely','pandas','numpy','pyproj','pyogrio']},'python':platform.python_version(),'nodes':len(H),'directed_edges':H.number_of_edges(),'crs':str(H.graph['crs']),'validation':{'graphml_reload_passed':True,'invalid_lengths':bad,'boroughs':boroughs,'weak_component_count':len(components),'largest_component_sizes':[len(c) for c in components[:20]],'bridge_name_checks':checks,'gpkg_layers':layers},'limitations':['OSM completeness and pedestrian access tagging are not field verified.','Disconnected components retained; no artificial links added. Staten Island is not expected to have a pedestrian bridge connection to the other boroughs.','Bridge name presence is a screening check, not proof of every important connection.','No ferries, walking times, tract snapping, or optimization added.','Live Overpass responses can have different server timestamps; source_cache preserves exact responses.','Raw statewide PBF not included; Overpass JSON source responses are archived.']}
metadata['files']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in OUT.iterdir() if p.is_file()}
metadata['settings']['supplementary_filter']=supplement_filter
metadata['method']='OSMnx graph_from_polygon with default walk extraction plus pedestrian-permitted cycleways; both raw responses combined before topology simplification. Cached original extraction reused.'
metadata['limitations'].append('Supplement includes cycleways only where foot=yes, designated, or permissive. Access permissions remain dependent on OSM tags. This is a documented extension of the OSMnx walk filter.')
(OUT/'network_metadata.json').write_text(json.dumps(metadata,indent=2,default=str),encoding='utf-8')
(OUT/'README.txt').write_text('NYC pedestrian network\n\nLoad the canonical graph with:\nimport osmnx as ox\nG = ox.load_graphml("'+base+'.graphml")\n\nEdge length is in meters. GeoPackage contains directed nodes/edges for GIS inspection.\nSee network_metadata.json for validation, software versions, source settings and limitations.\nAll components are deliberately retained. No accessibility or optimization analysis performed.\nSource: OpenStreetMap contributors, ODbL https://www.openstreetmap.org/copyright\n',encoding='utf-8')
print('COMPLETE',OUT,flush=True)
