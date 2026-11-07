"""Acquire one coherent OSM walking snapshot without changing data/raw/."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, platform, gc
import requests, osmnx as ox, networkx as nx, geopandas as gpd

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--snapshot',default='2026-10-18T00:00:00Z')
    ap.add_argument('--download-only',action='store_true')
    args=ap.parse_args(); root=args.root.resolve()
    stamp=args.snapshot.replace('-','').replace(':','')
    out=root/'data/interim'/f'osm_snapshot_{stamp}'
    out.mkdir(parents=True,exist_ok=True)
    if (out/'checksums.json').exists() and (out/'network_metadata.json').exists():
        for name,digest in json.loads((out/'checksums.json').read_text(encoding='utf-8')).items():
            if sha(out/name)!=digest:raise ValueError('Frozen archive checksum mismatch: '+name)
        print('FROZEN_ARCHIVE_EXISTS_AND_CHECKSUMS_PASS',out,flush=True)
        return
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    walk=ox._overpass._get_network_filter('walk')
    shared='["highway"="cycleway"]["foot"~"^(yes|designated|permissive)$"]["access"!~"private"]["area"!~"yes"]'
    bbox='(40.46,-74.28,40.94,-73.67)'
    date_clause='' if args.snapshot=='latest' else f'[date:"{args.snapshot}"]'
    minimum_timestamp='2026-10-18T00:00:00Z' if args.snapshot=='latest' else args.snapshot
    query=f'[out:json][timeout:300]{date_clause};(way{walk}{bbox};way{shared}{bbox};);(._;>;);out;'
    source=out/'source_response.json'; attempts=[]
    if not source.exists():
        for url,method in [('https://overpass-api.de/api/interpreter','get'),('https://overpass-api.de/api/interpreter','post'),('https://overpass.kumi.systems/api/interpreter','get')]:
            try:
                print('REQUEST',method,url,flush=True)
                kwargs={'params':{'data':query}} if method=='get' else {'data':{'data':query}}
                r=getattr(requests,method)(url,headers={'User-Agent':'OSMnx Python package (https://github.com/gboeing/osmnx)'},timeout=330,**kwargs)
                r.raise_for_status(); data=r.json()
                timestamp=data.get('osm3s',{}).get('timestamp_osm_base','')
                if data.get('remark'):raise ValueError('Overpass remark: '+data['remark'])
                if not data.get('elements') or timestamp<minimum_timestamp:
                    raise ValueError(f'Source not current enough for requested snapshot: {timestamp}')
                source.write_bytes(r.content)
                (out/'source_request.json').write_text(json.dumps({'url':url,'method':method,'query':query,'requested_snapshot':args.snapshot,'database_timestamp':timestamp,'acquired_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'previous_attempts':attempts},indent=2),encoding='utf-8')
                print('DOWNLOADED',source.stat().st_size,'bytes',timestamp,flush=True)
                break
            except Exception as e:
                attempts.append({'url':url,'method':method,'error':str(e)[:500]});print('ATTEMPT FAILED',str(e)[:180],flush=True)
        else:
            (out/'acquisition_failure.json').write_text(json.dumps({'attempts':attempts,'status':'FAILED','original_archive_unchanged':True},indent=2),encoding='utf-8')
            raise RuntimeError('No coherent current snapshot obtained. Original archive is unchanged.')
    if args.download_only:return
    data=json.loads(source.read_text(encoding='utf-8'))
    if data.get('remark') or data['osm3s']['timestamp_osm_base']<minimum_timestamp:raise ValueError('Unacceptable cached response')
    boundary_path=root/'data/raw/osm/study_boundary.geojson'
    polygon=gpd.read_file(boundary_path).geometry.iloc[0]
    ox.settings.log_console=True
    ox.settings.useful_tags_way=list(dict.fromkeys(ox.settings.useful_tags_way+['foot','sidewalk','crossing','access','bridge','tunnel','layer']))
    original=ox._overpass._download_overpass_network
    # Feed a single archived union response through OSMnx's normal polygon,
    # buffering, topology, simplification and truncation pipeline.
    ox._overpass._download_overpass_network=lambda *a,**kw:iter([data])
    try:G=ox.graph_from_polygon(polygon,network_type='walk',simplify=True,retain_all=True,truncate_by_edge=True,custom_filter=[walk,shared])
    finally:ox._overpass._download_overpass_network=original
    del data;gc.collect()
    canonical=out/'nyc_walk.graphml';gis=out/'nyc_walk.gpkg'
    ox.save_graphml(G,canonical);ox.save_graph_geopackage(G,gis,directed=True)
    expected=(len(G),G.number_of_edges());del G;gc.collect()
    G=ox.load_graphml(canonical)
    if expected!=(len(G),G.number_of_edges()):raise AssertionError('Reload changed graph size')
    import math
    bad=sum(not math.isfinite(float(d.get('length',float('nan')))) or float(d.get('length',0))<=0 for _,_,d in G.edges(data=True))
    if bad:raise AssertionError(f'Invalid edge lengths: {bad}')
    comps=sorted(nx.weakly_connected_components(G),key=len,reverse=True)
    node_component={n:i for i,c in enumerate(comps) for n in c}
    boroughs={}
    nodes=ox.graph_to_gdfs(G,edges=False)
    for name in ['Manhattan','Brooklyn','Queens','Bronx','Staten_Island']:
        poly=gpd.read_file(root/f'data/raw/osm/{name}_boundary.geojson').geometry.iloc[0]
        mask=nodes.geometry.intersects(poly)
        boroughs[name]={'nodes':int(mask.sum()),'component_counts':nodes.loc[mask].index.to_series().map(node_component).value_counts().head(5).to_dict()}
        if mask.sum()<1000:raise AssertionError('Insufficient borough coverage: '+name)
    pairs={
        'Brooklyn Bridge':((-74.0047,40.7124),(-73.9895,40.7005)),
        'Manhattan Bridge':((-73.9955,40.7155),(-73.9850,40.6977)),
        'Williamsburg Bridge':((-73.9851,40.7184),(-73.9596,40.7129)),
        'Queensboro Bridge':((-73.9638,40.7590),(-73.9410,40.7510)),
        'High Bridge':((-73.9316175,40.8424395),(-73.9267378,40.8420028)),
        'Broadway Bridge':((-73.9224,40.8720),(-73.9100,40.8780)),
        'Pulaski Bridge':((-73.9534,40.7410),(-73.9510,40.7350)),
        'Marine Parkway Bridge':((-73.8857,40.5795),(-73.8846,40.5645)),
        'Cross Bay Bridge':((-73.8240,40.5980),(-73.8200,40.5860))}
    routes={}
    for label,(a,b) in pairs.items():
        def nearest(p):return min(G.nodes,key=lambda n:((G.nodes[n]['x']-p[0])*.756)**2+(G.nodes[n]['y']-p[1])**2)
        u,v=nearest(a),nearest(b)
        try:
            route=nx.shortest_path(G,u,v,weight='length')
            attrs=[min(G[x][y].values(),key=lambda d:d['length']) for x,y in zip(route,route[1:])]
            routes[label]={'route_found':True,'length_m':sum(d['length'] for d in attrs),'all_names_on_route':sorted({str(d.get('name','')) for d in attrs}),'end_nodes':[u,v],'approach_points_lon_lat':[a,b]}
        except nx.NetworkXNoPath:routes[label]={'route_found':False,'end_nodes':[u,v]}
    import importlib.metadata as im
    metadata={'status':'ACQUIRED_AND_STRUCTURALLY_VERIFIED','requested_snapshot':args.snapshot,'source_timestamp':json.loads((out/'source_request.json').read_text())['database_timestamp'],'source_responses_used':1,'source_mixing':False,'started_utc':started,'completed_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'nodes':len(G),'directed_edges':G.number_of_edges(),'crs':str(G.graph['crs']),'weak_components':len(comps),'strong_components':nx.number_strongly_connected_components(G),'largest_component_sizes':[len(c) for c in comps[:20]],'borough_coverage':boroughs,'crossing_routes':routes,'graphml_reload_passed':True,'nonpositive_or_invalid_lengths':bad,'retained_all_components':True,'artificial_links_added':False,'ferries_added':False,'settings':{'network_type':'walk','custom_filter_union':[walk,shared],'simplify':True,'retain_all':True,'truncate_by_edge':True,'query_bbox_south_west_north_east':[40.46,-74.28,40.94,-73.67],'boundary_path':str(boundary_path.relative_to(root)),'boundary_sha256':sha(boundary_path)},'software':{p:im.version(p) for p in ['osmnx','networkx','geopandas','shapely','pandas','numpy']},'python':platform.python_version(),'attribution':'OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright','interpretation':'Component counts are descriptive QA. Origin/entrance feasibility is not assessed until approved points exist. Crossing routes are structural screens; not exhaustive coverage or field access validation.','previous_mixed_date_archive':'data/raw/osm remains immutable; this new version is the preferred network for later work after reviewing this QA.'}
    (out/'network_metadata.json').write_text(json.dumps(metadata,indent=2,default=str),encoding='utf-8')
    checks={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='checksums.json'}
    (out/'checksums.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    if args.snapshot=='latest':
        frozen_out=out.with_name('osm_snapshot_'+metadata['source_timestamp'].replace('-','').replace(':',''))
        # Verify both absolute paths remain direct children of the intended
        # interim directory before renaming the completed acquisition folder.
        interim=(root/'data/interim').resolve()
        if out.resolve().parent!=interim or frozen_out.resolve().parent!=interim:raise ValueError('Unsafe archive destination')
        if frozen_out.exists():raise FileExistsError('Refusing to replace existing frozen acquisition')
        print('FREEZE',out.resolve(),'TO',frozen_out.resolve(),flush=True)
        out.rename(frozen_out);out=frozen_out
    print('COMPLETE',out,metadata['nodes'],metadata['directed_edges'],flush=True)

if __name__=='__main__':main()
