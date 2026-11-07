"""Reuses established transverse/shared-node crossing QA with approved primary policy."""
import ast,collections,json
import numpy as np,geopandas as gpd,shapely
from approach_a_spatial_qa import tags
def extract(pg,edges,nodegeom,comp,ways,special_nodes,special_xy,decide):
    valid=pg.geometry.is_valid
    incident=collections.defaultdict(list)
    for i,r in enumerate(edges.itertuples()):
        incident[r.u].append(i);incident[r.v].append(i)
    ev=gpd.GeoDataFrame([{'osm_node':n,'tags':json.dumps(ts),'geometry':shapely.Point(*special_xy[n])} for n,ts in special_nodes.items()],crs=4326).to_crs(32618)
    evt=shapely.STRtree(ev.geometry.to_numpy())
    print('Enumerate boundary crossings on unchanged valid property geometry',flush=True)
    shapely.prepare(pg.geometry.to_numpy())
    parkids=pg.index[valid].to_numpy();tree=shapely.STRtree(edges.geometry.to_numpy());revpairs=tree.query(pg.loc[valid].geometry.to_numpy(),predicate='intersects');pairs=np.array([revpairs[1],revpairs[0]]);print('Property-edge intersecting pairs',pairs.shape[1],flush=True)
    records=[];proxy_geoms=[];pair_count=0
    def edge_permission(row):
        hw=tags(row.highway);reasons=[]
        if row.policy_state not in ['KEEP','KEEP_FLAG','KEEP_OVERRIDE']:reasons.append('PRIMARY_ROUTING_POLICY_'+row.policy_state)
        if not hw or not hw.issubset({'footway','path','pedestrian','steps','cycleway'}):reasons.append('ROAD_OR_MIXED_HIGHWAY_REQUIRES_REVIEW')
        ids=ast.literal_eval(str(row.osmid)) if str(row.osmid).startswith('[') else [int(row.osmid)]
        if any(ways[int(w)]['tags'].get('highway')=='cycleway' and ways[int(w)]['tags'].get('foot') not in ['yes','designated','permissive'] for w in ids):reasons.append('CYCLEWAY_FOOT_PERMISSION_NOT_EXPLICIT_ON_SOURCE_WAY')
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
                barrier=ts.get('barrier','');state,why=decide(ts,True)
                if state in ['EXCLUDE','AMBIGUOUS_HOLD']:reasons.append('NEARBY_NODE_'+state+':'+why)
                if ts.get('entrance') in ['yes','main','entrance'] or barrier in ['entrance','gate','swing_gate','kissing_gate']:entrance=True
            rejected=any('EXCLUDE' in x for x in reasons)
            status='REJECT' if rejected else ('REVIEW' if reasons else 'PROVISIONAL_QA_PASS')
            if node is not None:au=av=node;cu=cv=0.
            else:au=int(row.u);av=int(row.v);cu=float(row.length)*station/L if L else None;cv=float(row.length)-cu if L else None
            records.append({'park_property_id':pg.park_property_id.iloc[pi],'borough':pg.borough.iloc[pi],'edge_index':int(ei),'u':int(row.u),'v':int(row.v),'key':int(row.key),'osm_way_id':row.osmid,'highway':row.highway,'kind':kind,'status':status,'reasons':';'.join(sorted(set(reasons))),'entrance_or_gate_tag_nearby':entrance,'evidence_tier':1 if entrance else 2,'nearby_node_evidence':';'.join(evnotes),'station_m_projected':station,'edge_geometry_length_m':L,'edge_frozen_length_m':float(row.length),'anchor_u':au,'anchor_v':av,'anchor_u_offset_m':cu,'anchor_v_offset_m':cv,'edge_endpoint_alignment_m':align,'access_snap_to_unrelated_node_m':0.,'component_id':comp[au],'proxy_official':False})
            proxy_geoms.append(pt)
    proxies=gpd.GeoDataFrame(records,geometry=proxy_geoms,crs=32618);proxies['proxy_id']=['PX'+str(i).zfill(6) for i in range(len(proxies))]
    return proxies
