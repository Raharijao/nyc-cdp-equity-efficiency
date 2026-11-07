"""Render the six longest diagnostic origin snaps with readable relative axes."""
from pathlib import Path
import argparse,json
import pandas as pd,geopandas as gpd,shapely
from shapely.affinity import translate
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
root=args.root.resolve();out=args.out.resolve();a=json.loads((root/'docs/current_artifacts.json').read_text())
origins=pd.read_csv(out/'tables/tract_origin_diagnostics.csv',dtype={'GEOID':str}).nlargest(6,'snap_distance_m')
tracts=pd.read_csv(root/a['core_directory']/'tract_svi_join.csv',dtype={'GEOID':str}).set_index('GEOID')
points=gpd.GeoSeries(shapely.points(origins.origin_longitude,origins.origin_latitude),crs=4326).to_crs(32618)
where='osmid IN ('+','.join(str(v) for v in origins.nearest_node)+')'
nodes=gpd.read_file(root/a['preferred_network_gpkg'],layer='nodes',where=where,columns=['osmid']).to_crs(32618).set_index('osmid')
fig,axs=plt.subplots(2,3,figsize=(13,9.5))
for ax,(_,r),pt in zip(axs.ravel(),origins.iterrows(),points):
    geom=gpd.GeoSeries([shapely.from_wkt(tracts.loc[r.GEOID,'the_geom'])],crs=4326).to_crs(32618).iloc[0]
    node=nodes.loc[r.nearest_node].geometry;dx=node.x-pt.x;dy=node.y-pt.y
    gpd.GeoSeries([translate(geom,xoff=-pt.x,yoff=-pt.y)]).boundary.plot(ax=ax,color='#89929b',linewidth=1)
    ax.scatter([0],[0],c='#135c99',s=32,label='Proposed origin');ax.scatter([dx],[dy],c='#b32c67',s=32,label='Nearest node');ax.plot([0,dx],[0,dy],c='#b32c67',linewidth=1)
    half=max(200,abs(dx)*.65,abs(dy)*.65);cx=dx/2;cy=dy/2
    ax.set_xlim(cx-half,cx+half);ax.set_ylim(cy-half,cy+half);ax.set_aspect('equal')
    ax.xaxis.set_major_locator(MaxNLocator(4));ax.yaxis.set_major_locator(MaxNLocator(4));ax.tick_params(labelsize=8)
    ax.set_xlabel('East of proposed origin (m)',fontsize=8);ax.set_ylabel('North of proposed origin (m)',fontsize=8);ax.grid(alpha=.15)
    ax.set_title(f'{r.GEOID} | {r.snap_distance_m:,.0f} m',fontsize=11)
handles,labels=axs.ravel()[0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',ncol=2,bbox_to_anchor=(.5,.947))
fig.suptitle('Six longest origin-to-node displacements',fontsize=17,y=.99)
fig.text(.02,.015,'Schematic under provisional CSV CRS. Straight displacement is not a walking route or barrier/access validation.',fontsize=9,color='#46525e')
fig.tight_layout(rect=(.01,.05,.99,.91));fig.savefig(out/'maps/six_longest_origin_snaps.png',dpi=160);plt.close(fig)
print('Refined six-panel origin review map')
