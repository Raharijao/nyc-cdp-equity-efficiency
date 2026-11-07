from pathlib import Path
import sqlite3,networkx as nx,json,math
out=Path(__file__).resolve().parent.parent/'outputs/NYC_pedestrian_network'
c=sqlite3.connect(next(out.glob('*.gpkg')))
G=nx.Graph()
for u,v,length,name,bridge in c.execute('select u,v,length,name,bridge from edges'):
    if not G.has_edge(u,v) or float(length)<G[u][v]['length']:
        G.add_edge(u,v,length=float(length),name=name,bridge=bridge)
a=(-73.9316175,40.8424395);b=(-73.9267378,40.8420028)
nodes=list(c.execute('select osmid,x,y from nodes'))
def nearest(p):return min(nodes,key=lambda n:((float(n[1])-p[0])*.756)**2+(float(n[2])-p[1])**2)[0]
u,v=nearest(a),nearest(b)
path=nx.shortest_path(G,u,v,weight='length')
attrs=[G[x][y] for x,y in zip(path,path[1:])]
names=sorted({str(d['name']) for d in attrs if d['bridge'] and d['bridge']!='no'})
result={'route_found':True,'distance_m':sum(d['length'] for d in attrs),'bridge_names_on_route':names,'snapped_nodes':[u,v],'approach_points_lon_lat':[a,b]}
result['all_names_on_route']=sorted({str(d['name']) for d in attrs})
p=out/'network_metadata.json';d=json.loads(p.read_text());d['validation']['crossing_route_checks']['High Bridge']=result;p.write_text(json.dumps(d,indent=2),encoding='utf-8')
p=out/'validation_report.txt';lines=p.read_text().splitlines();lines=[f"  High Bridge: {result['distance_m']:.0f} meters; tagged bridges on route: {names}" if line.startswith('  High Bridge:') else line for line in lines];p.write_text('\n'.join(lines),encoding='utf-8')
print(result)
