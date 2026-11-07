from pathlib import Path
s=Path('src/analysis/approach_a_spatial_qa.py').read_text()
s=s[s.index('    # Enumerate boundary crossings') if '    # Enumerate boundary crossings' in s else s.index("    print('Enumerate boundary crossings"):s.index("    passed=proxies.loc")]
a=s.index('    def edge_permission');b=s.index('    # Every edge is oriented',a)
s=s[:a]+'''    def edge_permission(row):
        hw=tags(row.highway);reasons=[]
        if row.policy_state not in ['KEEP','KEEP_FLAG','KEEP_OVERRIDE']:reasons.append('PRIMARY_ROUTING_POLICY_'+row.policy_state)
        if not hw or not hw.issubset({'footway','path','pedestrian','steps','cycleway'}):reasons.append('ROAD_OR_MIXED_HIGHWAY_REQUIRES_REVIEW')
        ids=ast.literal_eval(str(row.osmid)) if str(row.osmid).startswith('[') else [int(row.osmid)]
        if any(ways[int(w)]['tags'].get('highway')=='cycleway' and ways[int(w)]['tags'].get('foot') not in ['yes','designated','permissive'] for w in ids):reasons.append('CYCLEWAY_FOOT_PERMISSION_NOT_EXPLICIT_ON_SOURCE_WAY')
        if (tags(row.bridge)-{'no','false','0'}) or (tags(row.tunnel)-{'no','false','0'}) or (tags(row.layer)-{'0','0.0'}):reasons.append('GRADE_SEPARATION_OR_LAYER_REVIEW')
        return reasons
''' +s[b:]
a=s.index("                barrier=ts.get");b=s.index("                if ts.get('entrance')",a)
s=s[:a]+'''                barrier=ts.get('barrier','');state,why=decide(ts,True)
                if state in ['EXCLUDE','AMBIGUOUS_HOLD']:reasons.append('NEARBY_NODE_'+state+':'+why)
''' +s[b:]
s=s.replace("rejected=any(x in reasons for x in ['RESTRICTED_ACCESS','NEARBY_RESTRICTED_OR_LOCKED_OSM_NODE'])", "rejected=any('EXCLUDE' in x for x in reasons)")
prefix='''"""Reuses established transverse/shared-node crossing QA with approved primary policy."""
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
'''
Path('src/analysis/midterm_crossings.py').write_text(prefix+s+'    return proxies\n')
