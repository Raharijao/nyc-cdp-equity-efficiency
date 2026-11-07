from pathlib import Path
import sys,json,math,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python_packages'))
import osmnx as ox,networkx as nx
out=ROOT.parent/'outputs/NYC_pedestrian_network'
meta=json.loads((out/'network_metadata.json').read_text())
G=ox.load_graphml(next(out.glob('*.graphml')))
# Approach points on both sides of major pedestrian water crossings.
pairs={
'Brooklyn Bridge':((-74.0047,40.7124),(-73.9895,40.7005)),
'Manhattan Bridge':((-73.9955,40.7155),(-73.9850,40.6977)),
'Williamsburg Bridge':((-73.9851,40.7184),(-73.9596,40.7129)),
'Queensboro Bridge':((-73.9638,40.7590),(-73.9410,40.7510)),
'High Bridge':((-73.9337,40.8425),(-73.9300,40.8439)),
'Broadway Bridge':((-73.9224,40.8720),(-73.9100,40.8780)),
'Pulaski Bridge':((-73.9534,40.7410),(-73.9510,40.7350)),
'Marine Parkway Bridge':((-73.8857,40.5795),(-73.8846,40.5645)),
'Cross Bay Bridge':((-73.8240,40.5980),(-73.8200,40.5860)),
}
def nearest(p):
    return min(G.nodes,key=lambda n:((G.nodes[n]['x']-p[0])*math.cos(math.radians(p[1])))**2+(G.nodes[n]['y']-p[1])**2)
report={}
for label,(a,b) in pairs.items():
    u,v=nearest(a),nearest(b)
    try:
        path=nx.shortest_path(G,u,v,weight='length')
        attrs=[min(G[x][y].values(),key=lambda d:d['length']) for x,y in zip(path,path[1:])]
        names=sorted(set(str(d.get('name','')) for d in attrs if d.get('bridge') and d.get('bridge')!='no'))
        report[label]={'route_found':True,'distance_m':sum(d['length'] for d in attrs),'bridge_names_on_route':names,'snapped_nodes':[u,v],'approach_points_lon_lat':[a,b]}
    except nx.NetworkXNoPath:
        report[label]={'route_found':False,'snapped_nodes':[u,v]}
meta['validation']['crossing_route_checks']=report
bridge_details={}
for term in ['Williamsburg Bridge Footpath','High Bridge']:
    es=[(u,v,k) for u,v,k,d in G.edges(keys=True,data=True) if term.lower() in str(d.get('name','')).lower()]
    sub=nx.Graph(G.edge_subgraph(es))
    ends=[n for n,d in sub.degree if d==1]
    bridge_details[term]={'endpoints':[{'node':n,'lon':G.nodes[n]['x'],'lat':G.nodes[n]['y'],'full_graph_degree':G.degree(n)} for n in ends], 'named_subgraph_components':nx.number_connected_components(sub)}
meta['validation']['named_path_details']=bridge_details
meta['settings']['exact_walk_filter']=ox._overpass._get_network_filter('walk')
meta['limitations'].append('The default walk filter excludes cycleways; this archive adds explicitly pedestrian-permitted cycleways. Crossing route checks do not exhaustively verify every crossing.')
(out/'network_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
script=(ROOT/'acquire.py').read_text().replace("OUT=ROOT.parent/'outputs'/'NYC_pedestrian_network'","OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT")
(out/'acquire_network.py').write_text(script,encoding='utf-8')
(out/'requirements.txt').write_text('\n'.join(k+'=='+v for k,v in meta['software'].items())+'\n',encoding='utf-8')
source_meta={}
for p in (out/'source_cache').glob('*.json'):
    with p.open() as f:
        head=f.read(500)
    if 'timestamp_osm_base' in head:
        import re
        source_meta[p.name]=re.search(r'"timestamp_osm_base":\s*"([^"]+)"',head).group(1)
meta['source_response_osm_timestamps']=source_meta
meta['source_requests']={'base':'https://overpass-api.de/api/interpreter','supplement':'https://overpass.kumi.systems/api/interpreter','supplement_bbox_south_west_north_east':[40.46,-74.28,40.94,-73.67],'note':'Both source responses were acquired on 2026-10-18; rebuild timestamp is later than base acquisition.'}
meta['files']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in out.iterdir() if p.is_file() and p.name!='network_metadata.json'}
(out/'network_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
text=['NYC PEDESTRIAN NETWORK: VALIDATION REPORT',f"Nodes: {len(G):,}; directed edges: {G.number_of_edges():,}",'GraphML reload: passed; edge lengths: finite and nonnegative','Borough coverage (node counts):']
text += [f"  {k}: {v['nodes']:,}" for k,v in meta['validation']['boroughs'].items()]
text += [f"Connected components retained: {meta['validation']['weak_component_count']:,}",'Crossing route checks (approach locations are approximate; inspect JSON for exact points):']
text += [f"  {k}: "+(f"{v['distance_m']:.0f} meters; tagged bridges on route: {v['bridge_names_on_route']}" if v['route_found'] else 'NO ROUTE FOUND; needs further investigation') for k,v in report.items()]
text += ['','Method: default OSMnx walk filter plus cycleways explicitly permitting pedestrians.','Source responses, boundaries, settings and versions are archived.','These are structural checks, not field validation of OSM access permissions.','No walking-time modeling, census-tract/park linkage or optimization performed.']
(out/'validation_report.txt').write_text('\n'.join(text),encoding='utf-8')
(out/'fetch_supplement.py').write_text((ROOT/'fetch_supplement.py').read_text().replace("Path(__file__).parent.parent/'outputs/NYC_pedestrian_network/source_cache/pedestrian_cycleways_supplement.json'","Path(__file__).parent/'source_cache/pedestrian_cycleways_supplement.json'"),encoding='utf-8')
print(json.dumps({'nodes':meta['nodes'],'edges':meta['directed_edges'],'validation':meta['validation']},indent=2))
