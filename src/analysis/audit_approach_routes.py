"""Independent route arithmetic and explicit no-path investigation, no source edits."""
from pathlib import Path
import sys,json,sqlite3,math,ast,argparse
import pandas as pd,geopandas as gpd,shapely,networkx as nx,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pyproj import Transformer
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();root=args.root;out=args.out
art=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));net=root/art['preferred_network_gpkg'];core=root/art['core_directory']
routes=pd.read_csv(out/'tables/sample_routes_and_no_path_cases.csv',dtype={'GEOID':str});proxies=gpd.read_file(out/'provisional_spatial_qa.gpkg',layer='boundary_crossing_diagnostics');passed=proxies.loc[proxies.status.eq('PROVISIONAL_QA_PASS')];single=pd.read_csv(out/'tables/single_access_sensitivity_FIXED_RULE.csv');orig=pd.read_csv(out/'tables/origin_connectivity_QA_SUPERSET_ALL_TRACTS.csv',dtype={'GEOID':str});orig=orig.loc[orig.method.eq('largest_component_point_on_surface')].set_index('GEOID')
G=nx.Graph()
def tagset(v):
    if v is None or str(v).strip().lower() in {'','nan','none','null'}:return set()
    s=str(v)
    return {str(x).lower() for x in ast.literal_eval(s)} if s.startswith('[') else {s.lower()}
def restriction(foot,access):
    reasons=[]
    if tagset(foot)&{'no','private','customers','permit','use_sidepath'}:reasons.append('FOOT_RESTRICTION_REVIEW')
    if tagset(access)&{'no','private','customers','permit','delivery','agricultural','forestry'}:reasons.append('ACCESS_RESTRICTION_CHECK_FOOT_OVERRIDE')
    return ';'.join(reasons)
with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:
    nodes=pd.read_sql_query('select osmid,x,y from nodes',c);G.add_nodes_from(nodes.osmid)
    for u,v,k,l,foot,access in c.execute('select u,v,key,length,foot,access from edges where u < v'):
        if not G.has_edge(u,v) or l<G[u][v]['length']:G.add_edge(u,v,length=l,key=k,foot=foot,access=access)
    inventory=pd.read_sql_query('select highway,foot,access,count(*) as directed_edges from edges group by highway,foot,access',c);inventory['permission_review_reason']=[restriction(f,a) for f,a in zip(inventory.foot,inventory.access)];inventory.to_csv(out/'tables/frozen_graph_permission_tag_inventory.csv',index=False)
    rtrees=c.execute("select name from sqlite_master where name like 'rtree%'").fetchall();print(rtrees,flush=True)
nodeframe=gpd.GeoDataFrame(nodes[['osmid']],geometry=gpd.points_from_xy(nodes.x,nodes.y),crs=4326).to_crs(32618);nodegeom=dict(zip(nodeframe.osmid,nodeframe.geometry))
park=pd.read_csv(core/'parks_attributes_clean.csv',dtype={'park_property_id':str});parks=gpd.GeoDataFrame(park[['park_property_id']],geometry=shapely.from_wkt(park.multipolygon),crs=4326).to_crs(32618)
tract=pd.read_csv(core/'tract_svi_join.csv',dtype={'GEOID':str});tracts=gpd.GeoDataFrame(tract[['GEOID']],geometry=shapely.from_wkt(tract.the_geom),crs=4326).to_crs(32618)
og=gpd.read_file(out/'provisional_spatial_qa.gpkg',layer='diagnostic_origin_comparison');og['GEOID']=og.GEOID.astype(str)
audit=[];paths=[];invest=[];restricted_steps=[];inside_review=[]
for r in routes.itertuples():
    start=int(r.origin_node);ps=passed.loc[passed.park_property_id.eq(r.park_property_id)]
    targetgeom=parks.loc[parks.park_property_id.eq(r.park_property_id)].geometry.iloc[0];actual_origin=og.loc[og.GEOID.eq(r.GEOID)&og.method.eq('largest_component_point_on_surface')].geometry.iloc[0]
    inside_review.append({'sample_id':r.sample_id,'GEOID':r.GEOID,'park_property_id':r.park_property_id,'diagnostic_origin_inside_target':targetgeom.covers(actual_origin),'network_origin_node_inside_target':targetgeom.covers(nodegeom[start]),'policy':'Boundary-proxy distance retained for QA; do not infer zero cost or an interior CDP location without a project decision'})
    if r.status=='PATH_FOUND':
        dist=nx.single_source_dijkstra_path_length(G,start,weight='length')
        options=[]
        for x in ps.itertuples():
            for end,offset in [(int(x.anchor_u),x.anchor_u_offset_m),(int(x.anchor_v),x.anchor_v_offset_m)]:
                if end in dist:options.append((dist[end]+offset,x.proxy_id,end,offset))
        global_best=min(options)[0];selected=ps.loc[ps.proxy_id.eq(r.selected_proxy)].iloc[0];chosen=[]
        for end,offset in [(int(selected.anchor_u),selected.anchor_u_offset_m),(int(selected.anchor_v),selected.anchor_v_offset_m)]:
            if end in dist:chosen.append((dist[end]+offset,selected.proxy_id,end,offset))
        cost,pid,end,offset=min(chosen);assert abs(cost-global_best)<1e-6
        path=nx.shortest_path(G,start,end,weight='length');steps=[{'u':int(u),'v':int(v),'key_in_u_less_v_mirror':int(G[u][v]['key']),'length_m':G[u][v]['length'],'foot':G[u][v]['foot'],'access':G[u][v]['access']} for u,v in zip(path[:-1],path[1:])];total=sum(x['length_m'] for x in steps)+offset
        for step in steps:
            reason=restriction(step['foot'],step['access'])
            if reason:restricted_steps.append({'sample_id':r.sample_id,**step,'reason':reason})
        assert abs(total-r.multi_access_distance_m)<1e-6 and pid==r.selected_proxy
        one=single.loc[single.park_property_id.eq(r.park_property_id)].iloc[0];vals=[dist[int(n)]+o for n,o in [(one.anchor_u,one.anchor_u_offset_m),(one.anchor_v,one.anchor_v_offset_m)] if int(n) in dist];onecost=min(vals) if vals else None
        assert (onecost is None and pd.isna(r.single_access_distance_m)) or abs(onecost-r.single_access_distance_m)<1e-6
        audit.append({'sample_id':r.sample_id,'status':'PASS','path_edge_sum_m':sum(x['length_m'] for x in steps),'same_edge_offset_m':offset,'reported_distance_m':r.multi_access_distance_m,'recomputed_distance_m':total,'proxy_id':pid,'anchor_node':end,'single_access_recomputed_m':onecost})
        paths.append({'sample_id':r.sample_id,'origin_node':start,'anchor_node':end,'proxy_id':pid,'path_node_ids':[int(n) for n in path],'original_edge_steps':steps,'same_edge_offset_m':offset,'cost_m':total})
        if r.route_straight_ratio>3:invest.append({'sample_id':r.sample_id,'finding':'DETOUR_REVIEW','evidence':f'Ratio {r.route_straight_ratio:.2f}; graph path arithmetic verified. Requires contextual crossing/barrier and network-path inspection; no shortcut inserted.'})
    else:
        component=nx.node_connected_component(G,start);anchors=set(ps.anchor_u.astype('int64'))|set(ps.anchor_v.astype('int64'));assert not component.intersection(anchors)
        audit.append({'sample_id':r.sample_id,'status':'PASS_EXPECTED_NO_PATH','origin_component_nodes':len(component),'property_anchor_count':len(anchors),'reachable_property_anchors':0})
        finding='Expected Staten Island/mainland separation; negative control.' if r.sample_id.startswith('CONTROL') else 'Origin node component has no screened property-access anchor; retains explicit no-path. Nearest-node placement and local network gaps require project review, not automatic repair.'
        invest.append({'sample_id':r.sample_id,'finding':'COMPONENT_MISMATCH_CONFIRMED','evidence':finding})
        # Read a small region directly using the existing GeoPackage R-tree, never modify its index.
        pt=nodegeom[start];target=ps.geometry.iloc[ps.geometry.distance(pt).argmin()];extent=shapely.box(min(pt.x,target.x)-150,min(pt.y,target.y)-150,max(pt.x,target.x)+150,max(pt.y,target.y)+150)
        if extent.bounds[2]-extent.bounds[0]>6000 or extent.bounds[3]-extent.bounds[1]>6000:extent=shapely.box(pt.x-1500,pt.y-1500,pt.x+1500,pt.y+1500)
        ll=gpd.GeoSeries([extent],crs=32618).to_crs(4326).total_bounds
        with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:
            rows=c.execute('select e.u,e.v,e.geom from edges e join rtree_edges_geom r on e.fid=r.id where e.u<e.v and r.maxx>=? and r.minx<=? and r.maxy>=? and r.miny<=?',(float(ll[0]),float(ll[2]),float(ll[1]),float(ll[3]))).fetchall()
        def geom(blob):return blob[8+{0:0,1:32,2:48,3:48,4:64}[(blob[3]>>1)&7]:]
        local=gpd.GeoDataFrame({'same_origin_component':[u in component for u,v,b in rows]},geometry=shapely.from_wkb([geom(b) for u,v,b in rows]),crs=4326).to_crs(32618)
        fig,ax=plt.subplots(figsize=(9,7));local.plot(ax=ax,color='#bfc6cc',linewidth=.7);local.loc[local.same_origin_component].plot(ax=ax,color='#b92765',linewidth=2)
        tracts.loc[tracts.GEOID.eq(r.GEOID)].boundary.plot(ax=ax,color='#6c737d',linewidth=1)
        parks.loc[parks.park_property_id.eq(r.park_property_id)].boundary.plot(ax=ax,color='#278140',linewidth=1.4);ps.plot(ax=ax,color='#d2851d',markersize=15);ax.scatter([pt.x],[pt.y],color='#b92765',s=50,zorder=5)
        ax.set_xlim(extent.bounds[0],extent.bounds[2]);ax.set_ylim(extent.bounds[1],extent.bounds[3]);ax.set_aspect('equal');ax.set_title(f'{r.sample_id}: NO PATH\norigin component {len(component)} nodes; target {r.park_property_id}');fig.text(.02,.015,'Magenta = actual origin component; orange = property proxies on another component. No connector added.',fontsize=8);fig.savefig(out/'maps/routes'/f'{r.sample_id}.png',dpi=140,bbox_inches='tight');plt.close(fig)
pd.DataFrame(audit).to_csv(out/'tables/independent_sample_route_audit.csv',index=False);pd.DataFrame(invest).to_csv(out/'tables/route_exception_investigations.csv',index=False);(out/'sample_route_node_edge_audit.json').write_text(json.dumps(paths,indent=2),encoding='utf-8');print(pd.DataFrame(audit).to_string(index=False))
pd.DataFrame(restricted_steps,columns=['sample_id','u','v','key_in_u_less_v_mirror','length_m','foot','access','reason']).to_csv(out/'tables/sample_route_restricted_edges.csv',index=False)
pd.DataFrame(inside_review).to_csv(out/'tables/sample_origin_inside_property_review.csv',index=False)
og=gpd.read_file(out/'provisional_spatial_qa.gpkg',layer='diagnostic_origin_comparison');og['GEOID']=og.GEOID.astype(str)
selected=[]
for subset in [og.sort_values('LC_centroid_displacement_m',ascending=False),og.loc[og.origin_outside_polygon].sort_values('snap_m',ascending=False),og.sort_values('snap_m',ascending=False)]:
    selected.extend([x for x in subset.GEOID.drop_duplicates() if x not in selected][:3])
fig,axes=plt.subplots(3,3,figsize=(15,15));fig.subplots_adjust(hspace=.65,wspace=.4,top=.92,bottom=.08)
for ax,geoid in zip(axes.ravel(),selected):
    tractgeom=tracts.loc[tracts.GEOID.eq(geoid)];tractgeom.boundary.plot(ax=ax,color='#818b94',linewidth=.8);rows=og.loc[og.GEOID.eq(geoid)]
    for rr in rows.itertuples():
        col='#196aa1' if rr.method=='centroid' else '#bd285a';node=nodegeom[int(rr.nearest_node)];ax.scatter([rr.geometry.x],[rr.geometry.y],color=col,s=30,label='Centroid' if rr.method=='centroid' else 'Largest-part POS');ax.scatter([node.x],[node.y],color=col,marker='x',s=20);ax.plot([rr.geometry.x,node.x],[rr.geometry.y,node.y],color=col,linestyle='--',lw=.8)
    from matplotlib.ticker import MaxNLocator
    ax.set_aspect('equal');ax.tick_params(labelsize=6);ax.xaxis.set_major_locator(MaxNLocator(3));ax.yaxis.set_major_locator(MaxNLocator(4));ax.ticklabel_format(axis='both',style='plain',useOffset=False);ax.set_title(f'{geoid}\nLC–centroid {rows.LC_centroid_displacement_m.iloc[0]:.0f} m',fontsize=9)
axes.ravel()[0].legend(fontsize=7);fig.suptitle('Diagnostic origins and nearest-node displacements — no origin replacement');fig.text(.02,.01,'Blue = centroid; magenta = largest-component point-on-surface; crosses = graph nodes; dashed = unvalidated straight displacement.',fontsize=9);fig.savefig(out/'maps/origin_comparison_detail.png',dpi=140,bbox_inches='tight');plt.close(fig)
# The cross-borough negative control needs a city overview, not a cropped local street map.
control=routes.loc[routes.sample_id.eq('CONTROL_SI_MAINLAND')].iloc[0];si_nodes=nx.node_connected_component(G,int(control.origin_node));ps=passed.loc[passed.park_property_id.eq(control.park_property_id)];main_nodes=nx.node_connected_component(G,int(ps.anchor_u.iloc[0]))
fig,ax=plt.subplots(figsize=(9,9));nodeframe.plot(ax=ax,color='#c0c6cc',markersize=.15);nodeframe.loc[nodeframe.osmid.isin(main_nodes)].plot(ax=ax,color='#477da3',markersize=.15);nodeframe.loc[nodeframe.osmid.isin(si_nodes)].plot(ax=ax,color='#b72a68',markersize=.2);pt=nodegeom[int(control.origin_node)];ax.scatter([pt.x],[pt.y],s=75,color='#b72a68',edgecolor='black',label='Staten Island origin');ps.plot(ax=ax,color='#17926c',marker='*',markersize=90,label='Manhattan property proxies');ax.legend(fontsize=9);ax.set_aspect('equal');ax.set_axis_off();ax.set_title('Negative control: Staten Island → Manhattan\nDifferent frozen walking components; NO PATH');fig.text(.03,.02,'Blue = mainland component; magenta = Staten Island component; no connection or finite cost added.',fontsize=9);fig.savefig(out/'maps/routes/CONTROL_SI_MAINLAND.png',dpi=140,bbox_inches='tight');plt.close(fig)
