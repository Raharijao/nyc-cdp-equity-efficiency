"""Provisional Approach A QA; never produces an accessibility matrix or eligibility filter."""
from pathlib import Path
import argparse,ast,collections,csv,hashlib,json,math,shutil,sqlite3,time
import numpy as np,pandas as pd,geopandas as gpd,shapely,networkx as nx
from shapely.ops import substring
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BORO={'B':'Brooklyn','M':'Manhattan','Q':'Queens','R':'Staten Island','X':'Bronx'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tags(v):
    if v is None or (isinstance(v,float) and math.isnan(v)):return set()
    v=str(v).strip()
    if v.lower() in {'','nan','none','null','<na>'}:return set()
    if v.startswith('['):
        try:return {str(x).lower() for x in ast.literal_eval(v)}
        except (ValueError,SyntaxError):return {v.lower()}
    return {v.lower()}
def read_gpkg(path,table,columns,where='1=1'):
    # Read-only SQLite avoids driver-side feature scans and preserves every frozen edge.
    with sqlite3.connect(f'file:{path.as_posix()}?mode=ro',uri=True) as c:
        rows=c.execute('SELECT '+','.join(columns)+',geom FROM '+table+' WHERE '+where).fetchall()
    def wkb(blob):
        env=(blob[3]>>1)&7
        return blob[8+{0:0,1:32,2:48,3:48,4:64}[env]:]
    frame=pd.DataFrame([r[:-1] for r in rows],columns=columns)
    geoms=shapely.from_wkb([wkb(r[-1]) for r in rows])
    return gpd.GeoDataFrame(frame,geometry=geoms,crs=4326).to_crs(32618)
def elements(path):
    """Stream the existing Overpass elements, without loading the 339 MB archive."""
    dec=json.JSONDecoder()
    with path.open(encoding='utf-8') as f:
        buf=f.read(65536);i=buf.index('"elements"');buf=buf[buf.index('[',i)+1:]
        while True:
            buf=buf.lstrip(' \r\n\t,')
            if buf.startswith(']'):return
            try:obj,end=dec.raw_decode(buf)
            except json.JSONDecodeError:
                more=f.read(65536)
                if not more:raise
                buf+=more;continue
            yield obj;buf=buf[end:]
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    root=a.root;out=a.out;out.mkdir(parents=True,exist_ok=True)
    for sub in ['tables','maps/routes','maps/crossings','maps/geometry_repairs']: (out/sub).mkdir(parents=True,exist_ok=True)
    def save(df,name):df.to_csv(out/'tables'/name,index=False,lineterminator='\n')
    art=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));core=root/art['core_directory'];net=root/art['preferred_network_gpkg'];old=root/'outputs/integration_diagnostics_2026-10-19'
    checks=json.loads((net.parent/'checksums.json').read_text(encoding='utf-8'))
    print('Verify immutable inputs',flush=True)
    manifest=pd.read_csv(root/'docs/data_manifest.csv',dtype=str)
    verified=[]
    paths=[root/p for p in manifest.repository_path if p.startswith('data/raw/')]+[core/'parks_attributes_clean.csv',core/'tract_svi_join.csv',core/'parks_geometry_repair_review.csv']
    for p in paths:
        expected=manifest.loc[manifest.repository_path.eq(p.relative_to(root).as_posix()),'sha256'].iloc[0];actual=sha(p);assert actual==expected,p
        verified.append({'path':p.relative_to(root).as_posix(),'sha256':actual,'match':True})
    for name,expected in checks.items():
        actual=sha(net.parent/name);assert actual==expected,name
        verified.append({'path':(net.parent/name).relative_to(root).as_posix(),'sha256':actual,'match':True})
    save(pd.DataFrame(verified),'immutable_input_verification.csv')
    p=pd.read_csv(core/'parks_attributes_clean.csv',dtype={'park_property_id':str});t=pd.read_csv(core/'tract_svi_join.csv',dtype={'GEOID':str})
    assert len(p)==2061 and p.park_property_id.is_unique and len(t)==2325 and t.GEOID.is_unique
    p['borough']=p.BOROUGH.map(BORO)
    pg=gpd.GeoDataFrame(p[['park_property_id','borough','display_name','TYPECATEGORY','acres_reported']].copy(),geometry=shapely.from_wkt(p.multipolygon),crs=4326).to_crs(32618)
    tg=gpd.GeoDataFrame(t[['GEOID','BoroName','E_TOTPOP','RPL_THEMES']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618)
    valid=pg.geometry.is_valid;save(pg.loc[~valid].drop(columns='geometry').assign(reason='UNAPPROVED_INVALID_GEOMETRY_HELD_OUT'),'property_geometry_holdouts.csv')
    profile=p.groupby(['TYPECATEGORY','borough'],dropna=False).agg(properties=('park_property_id','size'),acreage_missing=('acres_reported',lambda s:s.isna().sum()),acreage_only_ge_0_5=('acres_reported',lambda s:s.ge(.5).sum()),acreage_only_ge_1=('acres_reported',lambda s:s.ge(1).sum()),acreage_only_ge_2=('acres_reported',lambda s:s.ge(2).sum())).reset_index();profile['approved_category_inclusion_count']=pd.NA;profile['eligibility']='PENDING_CATEGORY_FILTER';save(profile,'parks_category_borough_ACREAGE_ONLY.csv')
    background=tg.dissolve(by='BoroName')
    def base(ax):background.plot(ax=ax,color='#f0f2f3',edgecolor='#a0a7ae',linewidth=.5);ax.set_aspect('equal');ax.set_axis_off()
    def finish(fig,path,note='PROVISIONAL QA. OSM crossings are proxies, not official entrances. EPSG:32618.'):
        fig.text(.02,.015,note,fontsize=8);fig.savefig(out/path,dpi=140,bbox_inches='tight');plt.close(fig)
    fig,axs=plt.subplots(1,3,figsize=(15,6))
    for ax,threshold in zip(axs,[.5,1,2]):
        base(ax);pts=pg.loc[pg.acres_reported.ge(threshold)].geometry.representative_point();pts.plot(ax=ax,markersize=5,color='#197b87');ax.set_title(f'Total property acreage >= {threshold:g}: {len(pts):,}')
    finish(fig,'maps/acreage_only_property_distribution.png','Acreage only; category eligibility NOT approved. ACRES is total property area, not usable CDP area.')
    print('Read archived GIS graph mirror',flush=True)
    nodes=read_gpkg(net,'nodes',['osmid']);nodes['osmid']=nodes.osmid.astype('int64');nodegeom=dict(zip(nodes.osmid,nodes.geometry));print('Nodes read',flush=True)
    columns=['u','v','key','osmid','length','highway','foot','access','bridge','tunnel','layer']
    edges=read_gpkg(net,'edges',columns,'u < v').reset_index(drop=True);print('Edges read',len(edges),flush=True)
    G=nx.Graph();G.add_nodes_from(nodes.osmid);incident=collections.defaultdict(list)
    for i,r in enumerate(edges.itertuples()):
        incident[r.u].append(i);incident[r.v].append(i)
        if not G.has_edge(r.u,r.v) or r.length<G[r.u][r.v]['length']:G.add_edge(r.u,r.v,length=float(r.length),edge_index=i)
    components=sorted(nx.connected_components(G),key=lambda c:(-len(c),min(c)));comp={n:cid for c in components for cid in [min(c)] for n in c};sizes={min(c):len(c) for c in components};nodes['component_id']=nodes.osmid.map(comp)
    metadata=json.loads((root/art['preferred_network_metadata']).read_text(encoding='utf-8'));assert len(nodes)==355750 and len(components)==metadata['weak_components']==3216
    # Reverse-directed arc equivalence is checked before the undirected shortest-path view is used.
    with sqlite3.connect(f'file:{net.as_posix()}?mode=ro',uri=True) as c:
        arcs={(u,v,k):length for u,v,k,length in c.execute('select u,v,key,length from edges')}
        assert len(arcs)==1097026
        # Parallel-edge keys need not identify the same physical edge in reverse.
        same_key_mismatches=sum((v,u,k) not in arcs or abs(arcs[(v,u,k)]-length)>=1e-8 for (u,v,k),length in arcs.items())
        bypair=collections.defaultdict(list)
        for (u,v,k),length in arcs.items():bypair[u,v].append(length)
        assert all((v,u) in bypair and len(lengths)==len(bypair[v,u]) and all(abs(x-y)<1e-8 for x,y in zip(sorted(lengths),sorted(bypair[v,u]))) for (u,v),lengths in bypair.items())
        (out/'reciprocity_check.json').write_text(json.dumps({'status':'PASS','same_key_length_mismatches':same_key_mismatches,'reason':'parallel reverse keys differ; sorted endpoint-pair length multisets match within 1e-8 m','endpoint_pairs':len(bypair)},indent=2),encoding='utf-8')
    del bypair
    del arcs
    save(pd.DataFrame([{'component_id':min(c),'nodes':len(c),'share_nodes':len(c)/len(nodes)} for c in components]),'graph_component_sizes.csv')
    # Query the node index with prepared complex polygons, rather than the reverse.
    coverage=gpd.sjoin(background[['geometry']],nodes,predicate='intersects',how='inner').reset_index();coverage=coverage.rename(columns={'index':'BoroName'})
    assigned=set(coverage.osmid);outside=nodes.loc[~nodes.osmid.isin(assigned)].assign(BoroName=None);coverage=pd.concat([coverage[['BoroName','osmid','component_id']],outside[['BoroName','osmid','component_id']]],ignore_index=True)
    save(coverage.groupby('BoroName',dropna=False).agg(nodes=('osmid','size'),components=('component_id','nunique')).reset_index(),'graph_borough_coverage.csv')
    print('Centroid versus reused largest-component point-on-surface',flush=True)
    prior=pd.read_csv(old/'tables/tract_origin_diagnostics.csv',dtype={'GEOID':str})
    lc=gpd.GeoDataFrame(prior[['GEOID']].copy(),geometry=gpd.points_from_xy(prior.origin_longitude,prior.origin_latitude),crs=4326).to_crs(32618)
    assert lc.GEOID.tolist()==tg.GEOID.tolist()
    origin_rows=[];origin_points=[]
    for method,points in [('largest_component_point_on_surface',lc.geometry),('centroid',tg.geometry.centroid)]:
        frame=gpd.GeoDataFrame(tg.drop(columns='geometry'),geometry=points,crs=32618)
        near=gpd.sjoin_nearest(frame,nodes[['osmid','geometry']],how='left',distance_col='snap_m').sort_values(['GEOID','snap_m','osmid']).drop_duplicates('GEOID').set_index('GEOID').loc[tg.GEOID].reset_index()
        for i,row in enumerate(near.itertuples()):
            pt=points.iloc[i];geom=tg.geometry.iloc[i];nid=int(row.osmid);parts=list(geom.geoms) if geom.geom_type=='MultiPolygon' else [geom];share=max(v.area for v in parts)/sum(v.area for v in parts)
            rec={'GEOID':row.GEOID,'borough':row.BoroName,'E_TOTPOP':row.E_TOTPOP,'RPL_THEMES':row.RPL_THEMES,'method':method,'origin_outside_polygon':not geom.covers(pt),'components':len(parts),'largest_component_area_share':share,'largest_share_below_75pct':share<.75,'LC_centroid_displacement_m':lc.geometry.iloc[i].distance(geom.centroid),'displacement_over_250m':lc.geometry.iloc[i].distance(geom.centroid)>250,'nearest_node':nid,'snap_m':row.snap_m,'snap_over_100m':row.snap_m>100,'snap_over_250m':row.snap_m>250,'node_outside_tract':not geom.covers(nodegeom[nid]),'network_component':comp[nid],'network_component_size':sizes[comp[nid]],'origin_rule_approved':False,'working_crs':'EPSG:32618_APPROVED','source_csv_crs_verified':False}
            origin_rows.append(rec);origin_points.append(pt)
    origins=pd.DataFrame(origin_rows);save(origins,'origin_comparison_ALL_TRACTS_PROVISIONAL.csv');save(origins.loc[origins.origin_outside_polygon|origins.snap_over_100m|origins.largest_share_below_75pct|origins.displacement_over_250m],'origin_exceptions.csv')
    og=gpd.GeoDataFrame(origins,geometry=origin_points,crs=32618);og.to_file(out/'provisional_spatial_qa.gpkg',layer='diagnostic_origin_comparison',driver='GPKG')
    # Parse extra node access/barrier evidence from the SAME frozen response; no new OSM request.
    print('Stream frozen node restriction/entrance evidence',flush=True)
    evidence=[]
    for el in elements(net.parent/'source_response.json'):
        ts=el.get('tags',{})
        if el.get('type')=='node' and ('barrier' in ts or 'entrance' in ts or 'locked' in ts or ts.get('foot') in ['no','private'] or ts.get('access') in ['no','private','customers']):
            evidence.append({'osm_node':el['id'],'tags':json.dumps(ts,sort_keys=True),'geometry':shapely.Point(el['lon'],el['lat'])})
    ev=gpd.GeoDataFrame(evidence,crs=4326).to_crs(32618);evt=shapely.STRtree(ev.geometry.to_numpy())
    save(ev.drop(columns='geometry'),'frozen_node_barrier_entrance_evidence.csv')
    print('Enumerate boundary crossings on unchanged valid property geometry',flush=True)
    shapely.prepare(pg.geometry.to_numpy())
    parkids=pg.index[valid].to_numpy();tree=shapely.STRtree(edges.geometry.to_numpy());revpairs=tree.query(pg.loc[valid].geometry.to_numpy(),predicate='intersects');pairs=np.array([revpairs[1],revpairs[0]]);print('Property-edge intersecting pairs',pairs.shape[1],flush=True)
    records=[];proxy_geoms=[];pair_count=0
    def edge_permission(row):
        hw=tags(row.highway);reasons=[]
        if not hw or not hw.issubset({'footway','path','pedestrian','steps','cycleway'}):reasons.append('ROAD_OR_MIXED_HIGHWAY_REQUIRES_REVIEW')
        if 'cycleway' in hw and not tags(row.foot).intersection({'yes','designated','permissive'}):reasons.append('CYCLEWAY_FOOT_PERMISSION_NOT_EXPLICIT')
        if tags(row.access).intersection({'no','private','customers','permit','delivery','agricultural','forestry'}) or tags(row.foot).intersection({'no','private','use_sidepath','customers','permit'}):reasons.append('RESTRICTED_ACCESS')
        if tags(row.access).intersection({'unknown'}) or tags(row.foot).intersection({'unknown','destination'}):reasons.append('ACCESS_PERMISSION_REVIEW')
        if (tags(row.bridge)-{'no','false','0'}) or (tags(row.tunnel)-{'no','false','0'}) or (tags(row.layer)-{'0','0.0'}):reasons.append('GRADE_SEPARATION_OR_LAYER_REVIEW')
        return reasons
    # Every edge is oriented u -> v solely for station arithmetic. This does not alter topology.
    linecache={}
    def line_for(ei):
        if ei not in linecache:
            row=edges.iloc[ei];line=row.geometry
            if shapely.Point(line.coords[0]).distance(nodegeom[int(row.u)])>shapely.Point(line.coords[-1]).distance(nodegeom[int(row.u)]):line=shapely.reverse(line)
            linecache[ei]=line
        return linecache[ei]
    seen_endpoint=set()
    for ei,localpi in zip(*pairs):
        pi=int(parkids[localpi]);row=edges.iloc[int(ei)];geom=pg.geometry.iloc[pi];line=line_for(int(ei));cross=line.intersection(geom.boundary);pair_count+=1
        if pair_count%5000==0:print('Crossing pairs examined',pair_count,'records',len(records),flush=True)
        if cross.is_empty:continue
        points=[];overlap=False
        def unpack(g):
            nonlocal overlap
            if g.geom_type=='Point':points.append(g)
            elif hasattr(g,'geoms'):
                for sub in g.geoms:unpack(sub)
            else:overlap=True
        unpack(cross)
        if overlap:
            records.append({'park_property_id':pg.park_property_id.iloc[pi],'borough':pg.borough.iloc[pi],'edge_index':int(ei),'u':int(row.u),'v':int(row.v),'key':int(row.key),'status':'REVIEW','reasons':'BOUNDARY_LINEAR_OVERLAP','anchor_u':None,'anchor_v':None});proxy_geoms.append(cross.representative_point())
        for pt in points:
            station=line.project(pt);L=line.length
            reasons=edge_permission(row);kind='EDGE_INTERIOR';node=None
            if L<=0:reasons.append('ZERO_GEOMETRY_LENGTH')
            align=max(shapely.Point(line.coords[0]).distance(nodegeom[int(row.u)]),shapely.Point(line.coords[-1]).distance(nodegeom[int(row.v)]))
            if align>.5:reasons.append('EDGE_ENDPOINT_ALIGNMENT_OVER_0_5M')
            if min(station,L-station)<.05:
                node=int(row.u if station<L/2 else row.v);kind='EXISTING_SHARED_NODE'
                inside=False;outside=False
                # Require inside AND outside continuations on approved-tag edges at THIS exact graph node.
                for ej in incident[node]:
                    rr=edges.iloc[ej]
                    if edge_permission(rr):continue
                    ln=line_for(ej);dist=min(1,ln.length/2);sample=ln.interpolate(dist if int(rr.u)==node else ln.length-dist)
                    if sample.distance(geom.boundary)<.03:continue
                    if geom.contains(sample):inside=True
                    else:outside=True
                if not (inside and outside):reasons.append('NO_SHARED_NODE_INSIDE_OUTSIDE_PEDESTRIAN_CONTINUATION')
            else:
                delta=min(1,station/2,(L-station)/2);before=line.interpolate(station-delta);after=line.interpolate(station+delta)
                if geom.contains(before)==geom.contains(after) or min(before.distance(geom.boundary),after.distance(geom.boundary))<.03:reasons.append('TOUCH_OR_AMBIGUOUS_TRANSVERSE_CROSSING')
            nearby=evt.query(pt.buffer(2),predicate='intersects');evnotes=[];entrance=False
            for idx in nearby:
                ts=json.loads(ev.tags.iloc[idx]);evnotes.append(str(ev.osm_node.iloc[idx])+':'+ev.tags.iloc[idx])
                barrier=ts.get('barrier','');explicit=ts.get('foot') in ['yes','designated','permissive']
                if ts.get('locked')=='yes' or ts.get('foot') in ['no','private'] or ts.get('access') in ['no','private','customers']:reasons.append('NEARBY_RESTRICTED_OR_LOCKED_OSM_NODE')
                elif barrier and barrier not in ['bollard','cycle_barrier','entrance','kerb'] and not explicit:reasons.append('NEARBY_BARRIER_PERMISSION_REVIEW')
                if ts.get('entrance') in ['yes','main','entrance'] or barrier in ['entrance','gate','swing_gate','kissing_gate']:entrance=True
            rejected=any(x in reasons for x in ['RESTRICTED_ACCESS','NEARBY_RESTRICTED_OR_LOCKED_OSM_NODE'])
            status='REJECT' if rejected else ('REVIEW' if reasons else 'PROVISIONAL_QA_PASS')
            if node is not None:au=av=node;cu=cv=0.
            else:au=int(row.u);av=int(row.v);cu=float(row.length)*station/L if L else None;cv=float(row.length)-cu if L else None
            records.append({'park_property_id':pg.park_property_id.iloc[pi],'borough':pg.borough.iloc[pi],'edge_index':int(ei),'u':int(row.u),'v':int(row.v),'key':int(row.key),'osm_way_id':row.osmid,'highway':row.highway,'kind':kind,'status':status,'reasons':';'.join(sorted(set(reasons))),'entrance_or_gate_tag_nearby':entrance,'evidence_tier':1 if entrance else 2,'nearby_node_evidence':';'.join(evnotes),'station_m_projected':station,'edge_geometry_length_m':L,'edge_frozen_length_m':float(row.length),'anchor_u':au,'anchor_v':av,'anchor_u_offset_m':cu,'anchor_v_offset_m':cv,'edge_endpoint_alignment_m':align,'access_snap_to_unrelated_node_m':0.,'component_id':comp[au],'proxy_official':False})
            proxy_geoms.append(pt)
    proxies=gpd.GeoDataFrame(records,geometry=proxy_geoms,crs=32618);proxies['proxy_id']=['PX'+str(i).zfill(6) for i in range(len(proxies))]
    passed=proxies.loc[proxies.status.eq('PROVISIONAL_QA_PASS')].copy()
    if not len(passed):
        save(proxies.drop(columns='geometry'),'ALL_boundary_intersections_PROVISIONAL.csv')
        raise RuntimeError('No crossings passed; inspect preserved crossing reasons before proceeding')
    for r in passed.itertuples():assert comp[int(r.anchor_u)]==comp[int(r.anchor_v)]
    save(proxies.drop(columns='geometry'),'ALL_boundary_intersections_PROVISIONAL.csv');proxies.to_file(out/'provisional_spatial_qa.gpkg',layer='boundary_crossing_diagnostics',driver='GPKG')
    save(proxies.loc[~proxies.status.eq('PROVISIONAL_QA_PASS')].drop(columns='geometry'),'crossing_exceptions.csv')
    passed['component_size']=passed.component_id.map(sizes)
    # Single access sensitivity is a fixed property-side rule independent of all demand and route costs.
    single=passed.sort_values(['park_property_id','evidence_tier','component_size','u','v','key','station_m_projected'],ascending=[True,True,False,True,True,True,True]).drop_duplicates('park_property_id')
    save(single.drop(columns='geometry'),'single_access_sensitivity_FIXED_RULE.csv')
    accesscounts=proxies.groupby(['park_property_id','status']).size().unstack(fill_value=0).reset_index();prop=pg.drop(columns='geometry').merge(accesscounts,on='park_property_id',how='left').fillna({'PROVISIONAL_QA_PASS':0,'REVIEW':0,'REJECT':0});prop['geometry_valid']=valid.to_numpy();prop['eligibility']='NOT_APPROVED_QA_SUPERSET';save(prop,'property_access_coverage_QA_SUPERSET.csv')
    accessible_components=set(passed.component_id.astype('int64'));origins['has_any_QA_superset_access_in_component']=origins.network_component.isin(accessible_components);save(origins,'origin_connectivity_QA_SUPERSET_ALL_TRACTS.csv');save(origins.loc[~origins.has_any_QA_superset_access_in_component],'demand_components_without_QA_superset_access.csv')
    summaries=origins.groupby('method').agg(tracts=('GEOID','size'),outside_polygons=('origin_outside_polygon','sum'),snaps_over_100m=('snap_over_100m','sum'),snaps_over_250m=('snap_over_250m','sum'),components_occupied=('network_component','nunique'),no_QA_superset_access=('has_any_QA_superset_access_in_component',lambda s:(~s).sum())).reset_index();save(summaries,'origin_method_summary.csv')
    print(f'Crossings {len(proxies)}, provisional pass {len(passed)}, properties {passed.park_property_id.nunique()}',flush=True)
    fig,ax=plt.subplots(figsize=(9,9));base(ax);passed.plot(ax=ax,markersize=2,color='#11837c');ax.set_title('Screened boundary proxies: ALL properties QA superset');finish(fig,'maps/provisional_proxy_distribution.png')
    fig,ax=plt.subplots(figsize=(9,9));base(ax);og.loc[og.method.eq('largest_component_point_on_surface')].plot(ax=ax,markersize=2,color='#a6aeb5');og.loc[og.origin_outside_polygon|og.snap_over_250m].plot(ax=ax,markersize=10,color='#b42559');ax.set_title('Origin diagnostic exceptions: centroid and largest-part point');finish(fig,'maps/origin_exceptions.png')
    print('At least ten geographically separated successful sample routes, plus no-path controls',flush=True)
    lcrows=origins.loc[origins.method.eq('largest_component_point_on_surface')].copy();lcrows=lcrows.set_index('GEOID')
    routes=[];route_geoms=[];used_origins=set()
    def best_for(dist,ps):
        options=[]
        for rr in ps.itertuples():
            for nid,offset in [(int(rr.anchor_u),rr.anchor_u_offset_m),(int(rr.anchor_v),rr.anchor_v_offset_m)]:
                if nid in dist:options.append((dist[nid]+offset,rr.proxy_id,nid))
        return min(options) if options else None
    def route_test(geoid,pid,label):
        origin=lcrows.loc[geoid];start=int(origin.nearest_node);options=passed.loc[passed.park_property_id.eq(pid)];one=single.loc[single.park_property_id.eq(pid)]
        reach=options.component_id.eq(comp[start]).any()
        rec={'sample_id':label,'GEOID':geoid,'borough':origin.borough,'park_property_id':pid,'origin_node':start,'origin_snap_m_UNVALIDATED':origin.snap_m,'status':'PATH_FOUND' if reach else 'NO_PATH_COMPONENT_MISMATCH','origin_component':comp[start],'property_proxy_components':';'.join(str(int(v)) for v in sorted(options.component_id.unique())),'eligibility':'QA_SUPERSET_NOT_APPROVED','origin_to_node_connector_in_cost':False}
        if not reach:
            rec.update(multi_access_distance_m=None,single_access_distance_m=None,investigation='Exact frozen graph component mismatch; no connector or penalty inserted.');routes.append(rec);route_geoms.append(None);return
        dist,paths=nx.single_source_dijkstra(G,start,weight='length');best=best_for(dist,options);onebest=best_for(dist,one)
        cost,pxid,end=best;px=passed.loc[passed.proxy_id.eq(pxid)].iloc[0];path=paths[end];segments=[]
        for u,v in zip(path[:-1],path[1:]):
            ei=G[u][v]['edge_index'];line=line_for(ei)
            if int(edges.u.iloc[ei])!=u:line=shapely.reverse(line)
            segments.append(line)
        edge=line_for(int(px.edge_index));station=px.station_m_projected
        if px.kind=='EDGE_INTERIOR':segments.append(substring(edge,0,station) if end==int(px.u) else substring(edge,station,edge.length))
        lines=[s for s in segments if s.geom_type=='LineString' and s.length>0]
        routegeom=shapely.MultiLineString(lines) if lines else shapely.MultiLineString([])
        direct=nodegeom[start].distance(px.geometry);ratio=cost/direct if direct>0 else None
        assert onebest is None or cost<=onebest[0]+1e-6
        rec.update(multi_access_distance_m=cost,single_access_distance_m=onebest[0] if onebest else None,single_access_status='PATH_FOUND' if onebest else 'NO_PATH_COMPONENT_MISMATCH',selected_proxy=pxid,straight_node_to_proxy_m=direct,route_straight_ratio=ratio,path_nodes=len(path),investigation='Review detour' if ratio and ratio>3 else 'Graph path and proportional same-edge boundary offset verified')
        routes.append(rec);route_geoms.append(routegeom)
        fig,ax=plt.subplots(figsize=(9,7));pt0=nodegeom[start];pt1=px.geometry;bounds=routegeom.bounds if not routegeom.is_empty else shapely.MultiPoint([pt0,pt1]).bounds;pad=max(100,(bounds[2]-bounds[0])*.15,(bounds[3]-bounds[1])*.15);extent=shapely.box(bounds[0]-pad,bounds[1]-pad,bounds[2]+pad,bounds[3]+pad)
        local=edges.sindex.query(extent,predicate='intersects');edges.iloc[local].plot(ax=ax,color='#c2c8ce',linewidth=.45)
        pg.loc[pg.park_property_id.eq(pid)].plot(ax=ax,color='#d7e9cd',edgecolor='#5a8447',alpha=.65)
        if lines:gpd.GeoSeries([routegeom],crs=32618).plot(ax=ax,color='#145e9b',linewidth=2)
        options.plot(ax=ax,color='#dc9025',markersize=12);ax.scatter([pt0.x],[pt0.y],color='#b02955',s=35,zorder=5);ax.scatter([pt1.x],[pt1.y],color='#1a705a',marker='*',s=100,zorder=6)
        ax.set_xlim(extent.bounds[0],extent.bounds[2]);ax.set_ylim(extent.bounds[1],extent.bounds[3]);ax.set_aspect('equal');ax.tick_params(labelsize=7);ax.set_title(f'{label} | {origin.borough} | {pid}\n{geoid}: network distance {cost:.0f} m; single {onebest[0]:.0f} m' if onebest else f'{label} {pid}: multi {cost:.0f} m; single NO PATH')
        finish(fig,f'maps/routes/{label}.png','QA property, not approved candidate. Magenta: provisional network origin; green star: screened proxy. No validated origin connector.')
    # Two extreme north/south properties per borough provide reproducible geographic separation.
    for borough in BORO.values():
        available=set(lcrows.loc[lcrows.borough.eq(borough),'network_component'])
        props=single.loc[single.borough.eq(borough)&single.component_id.isin(available)].sort_values('park_property_id').copy();props['northing']=props.geometry.y
        targets=props.sort_values('northing').iloc[[0,-1]]
        for j,target in enumerate(targets.itertuples()):
            eligible=lcrows.loc[lcrows.borough.eq(borough)&lcrows.E_TOTPOP.gt(0)&lcrows.network_component.eq(int(target.component_id))&lcrows.snap_m.le(100)].copy()
            if eligible.empty:eligible=lcrows.loc[lcrows.borough.eq(borough)&lcrows.network_component.eq(int(target.component_id))].copy()
            eligible['distance']=[nodegeom[int(n)].distance(target.geometry) for n in eligible.nearest_node]
            eligible=eligible.loc[~eligible.index.isin(used_origins)].sort_values('distance');geoid=eligible.index[0];used_origins.add(geoid)
            route_test(geoid,target.park_property_id,borough.replace(' ','_')+'_'+str(j+1))
    # Actual origin components without any passed access in the entire QA superset.
    noaccess=lcrows.loc[~lcrows.has_any_QA_superset_access_in_component&lcrows.E_TOTPOP.gt(0)].sort_values('snap_m',ascending=False)
    for geoid,origin in noaccess.head(3).iterrows():
        options=single.loc[single.borough.eq(origin.borough)].copy();options['distance']=options.geometry.distance(nodegeom[int(origin.nearest_node)]);target=options.sort_values('distance').iloc[0];route_test(geoid,target.park_property_id,'NO_PATH_'+geoid)
    # Negative control across disconnected mainland/Staten Island components.
    si=lcrows.loc[lcrows.borough.eq('Staten Island')&lcrows.E_TOTPOP.gt(0)].sort_values('snap_m').iloc[0];main=single.loc[single.borough.eq('Manhattan')].iloc[0];route_test(si.name,main.park_property_id,'CONTROL_SI_MAINLAND')
    save(pd.DataFrame(routes),'sample_routes_and_no_path_cases.csv');rg=gpd.GeoDataFrame(pd.DataFrame(routes),geometry=route_geoms,crs=32618);rg.to_file(out/'provisional_spatial_qa.gpkg',layer='sample_routes',driver='GPKG')
    # Before/after repair artifacts already completed: exact reuse, never apply proposals.
    for file in (old/'maps/geometry_repairs').glob('*.png'):shutil.copy2(file,out/'maps/geometry_repairs'/file.name)
    for file in ['park_geometry_review_DECISIONS_PENDING.csv','geometry_repair_source_and_proposal.csv']:
        shutil.copy2(old/'tables'/file,out/'tables'/file)
    repairs=pd.read_csv(out/'tables/park_geometry_review_DECISIONS_PENDING.csv');assert len(repairs)==14 and repairs.proposed_valid.all()
    # Evidence images: successful and rejected/reviewed crossings, one per borough/status when present.
    review_samples=[]
    for borough in BORO.values():
        for status in ['PROVISIONAL_QA_PASS','REVIEW','REJECT']:
            choices=proxies.loc[proxies.borough.eq(borough)&proxies.status.eq(status)]
            if choices.empty:continue
            rr=choices.sort_values('proxy_id').iloc[0];review_samples.append(rr.drop('geometry').to_dict());pt=rr.geometry;extent=shapely.box(pt.x-80,pt.y-80,pt.x+80,pt.y+80);fig,ax=plt.subplots(figsize=(6,6));local=edges.sindex.query(extent,predicate='intersects');edges.iloc[local].plot(ax=ax,color='#b4bac1',linewidth=.8);pg.loc[pg.park_property_id.eq(rr.park_property_id)].boundary.plot(ax=ax,color='#26813d',linewidth=1.3);gpd.GeoSeries([edges.geometry.iloc[int(rr.edge_index)]],crs=32618).plot(ax=ax,color='#1a65a0',linewidth=2);ax.scatter([pt.x],[pt.y],color='#c22a58',s=40);ax.set_xlim(pt.x-80,pt.x+80);ax.set_ylim(pt.y-80,pt.y+80);ax.set_aspect('equal');ax.set_title(f'{borough} {rr.park_property_id} {rr.proxy_id}\n{status}',fontsize=10);finish(fig,f'maps/crossings/{borough.replace(" ","_")}_{status}.png')
    save(pd.DataFrame(review_samples),'crossing_visual_review_samples.csv')
    # Final immutable-input check after all computations.
    for entry in verified:assert sha(root/entry['path'])==entry['sha256']
    report={'run_date':'2026-10-19','scope':'PROVISIONAL_ALL_PROPERTIES_QA_SUPERSET_NO_ELIGIBILITY_APPROVAL','working_crs':'EPSG:32618 approved by project lead 2026-10-19','source_csv_crs_provenance':'PENDING; lon/lat interpreted as EPSG:4326 as in prepared inputs','properties':len(pg),'invalid_geometry_holdouts':int((~valid).sum()),'acreage_only_counts':{str(x):int(p.acres_reported.ge(x).sum()) for x in [.5,1,2]},'category_inclusion_counts':'NOT_REPORTED_NO_APPROVED_FILTER','graph_nodes':len(nodes),'graph_directed_edges':1097026,'graph_components':len(components),'crossing_status_counts':proxies.status.value_counts().to_dict(),'passed_proxy_properties':int(passed.park_property_id.nunique()),'property_superset_without_passed_proxy':int(len(pg)-passed.park_property_id.nunique()),'frozen_tagged_evidence_nodes':len(ev),'origin_summary':summaries.to_dict('records'),'sample_route_statuses':pd.DataFrame(routes).status.value_counts().to_dict(),'missing_rank_positive_population_tracts':int((t.E_TOTPOP.gt(0)&t.RPL_THEMES.isna()).sum()),'unmatched_preserved':t.loc[t.GEOID.eq('36085990100'),['GEOID','E_TOTPOP','RPL_THEMES']].fillna('MISSING').to_dict('records'),'repairs_reviewed_not_accepted':len(repairs),'graph_modified':False,'raw_inputs_unchanged':True,'final_matrix_produced':False}
    (out/'diagnostic_summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
