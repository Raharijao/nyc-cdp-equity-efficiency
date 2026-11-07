"""Directed same-edge-offset matrix job. Refuses any unresolved pre-matrix gate."""
import argparse,hashlib,heapq,json,math
from pathlib import Path
import numpy as np,pandas as pd,networkx as nx

def reverse_distances(graph,seeds):
    """Costs from each node to any crossing anchor with nonnegative edge offset.

    No artificial network connections: seeds initialize cost-to-boundary on their
    exact source edge. Incoming graph arcs are traversed in reverse for distances.
    """
    dist={};heap=[]
    for node,offset in seeds:
        if node not in graph or not math.isfinite(offset) or offset<0:raise ValueError('Invalid crossing anchor/offset')
        if offset<dist.get(node,float('inf')):dist[node]=offset;heapq.heappush(heap,(offset,node))
    while heap:
        cost,v=heapq.heappop(heap)
        if cost!=dist[v]:continue
        for u,attrs in graph.pred[v].items():
            length=float(attrs['length'])
            if not math.isfinite(length) or length<0:raise ValueError('Invalid frozen arc length')
            new=cost+length
            if new<dist.get(u,float('inf')):dist[u]=new;heapq.heappush(heap,(new,u))
    return dist

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out
    qa=pd.read_csv(out/'tables/pre_matrix_quality_summary.csv')
    if not qa.status.eq('PASS').all():raise RuntimeError('BLOCKED: unresolved pre-matrix QA; no matrix constructed')
    origins=pd.read_csv(out/'tables/integrated_tract_origin_and_cohort_audit.csv',dtype={'GEOID':str,'origin_node':'Int64'})
    origins=origins.loc[origins.principal_model_eligible].sort_values('GEOID')
    parks=pd.read_csv(out/'tables/all_property_screen_and_access.csv');parks=parks.loc[parks.preliminary_candidate_routable].sort_values('park_property_id')
    proxies=pd.read_csv(out/'tables/all_crossing_diagnostics.csv');proxies=proxies.loc[proxies.status.eq('PROVISIONAL_QA_PASS')]
    multi=nx.read_graphml(out/'routing_view/primary_walk.graphml.gz',node_type=int,force_multigraph=True);G=nx.DiGraph();G.add_nodes_from(multi)
    for u,v,d in multi.edges(data=True):
        l=float(d['length'])
        if not G.has_edge(u,v) or l<G[u][v]['length']:G.add_edge(u,v,length=l)
    del multi
    matrix=np.full((len(origins),len(parks)),np.inf,dtype=np.float64)
    for j,pid in enumerate(parks.park_property_id):
        seeds=[]
        for r in proxies.loc[proxies.park_property_id.eq(pid)].itertuples():
            if r.can_approach_from_u:seeds.append((int(r.anchor_u),float(r.anchor_u_offset_m)))
            if r.can_approach_from_v:seeds.append((int(r.anchor_v),float(r.anchor_v_offset_m)))
        if not seeds:raise ValueError('Candidate without directed validated access')
        d=reverse_distances(G,seeds);matrix[:,j]=[d.get(int(n),np.inf) for n in origins.origin_node]
        if j%25==0:print('Completed properties',j,'/',len(parks),flush=True)
    if not np.isfinite(matrix).any(axis=1).all():raise ValueError('A principal origin has no finite candidate cost')
    path=out/'preliminary_walking_distance_m.npz'
    np.savez_compressed(path,distance_m=matrix,GEOID=origins.GEOID.to_numpy(dtype=str),GISPROPNUM=parks.park_property_id.to_numpy(dtype=str))
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    metadata={'status':'READY_FOR_PRELIMINARY_MODELING','shape':list(matrix.shape),'population':int(origins.E_TOTPOP.sum()),'finite_cells':int(np.isfinite(matrix).sum()),'nonfinite_cells':int((~np.isfinite(matrix)).sum()),'units':'meters','sha256':digest,'access_cost':'minimum directed network distance + same-edge crossing offset','origin_connector_included':False}
    (out/'matrix_metadata.json').write_text(json.dumps(metadata,indent=2))
if __name__=='__main__':main()
