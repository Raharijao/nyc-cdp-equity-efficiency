from pathlib import Path
import argparse,hashlib,json,math,sqlite3
import networkx as nx,osmnx as ox

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description='Structural QA of the frozen GraphML without changing or selecting components.');ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root.resolve()
    folder=root/'data/raw/osm';graph=folder/'nyc_walk_2026-10-18.graphml';out=root/'data/interim/osm_original_qa';out.mkdir(parents=True,exist_ok=True)
    G=ox.load_graphml(graph)
    if (len(G),G.number_of_edges())!=(355757,1096928):raise ValueError('Frozen graph count drift')
    lengths=[float(d.get('length',float('nan'))) for _,_,d in G.edges(data=True)]
    invalid=sum(not math.isfinite(v) or v<=0 for v in lengths)
    if invalid:raise ValueError('Invalid/nonpositive lengths')
    # Weak components ignore arc direction when grouping connected nodes.
    components=sorted(nx.weakly_connected_components(G),key=len,reverse=True)
    sizes=[len(c) for c in components]
    source_metadata=json.loads((folder/'network_metadata.json').read_text())
    timestamp_map=source_metadata['source_response_osm_timestamps']
    connection=sqlite3.connect(f'file:{(folder/"nyc_walk_2026-10-18.gpkg").as_posix()}?mode=ro',uri=True)
    counts={t:connection.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ['nodes','edges']}
    layers=connection.execute('SELECT table_name,geometry_type_name,srs_id FROM gpkg_geometry_columns').fetchall()
    connection.close()
    if counts!={'nodes':len(G),'edges':G.number_of_edges()}:raise ValueError('GIS/topology counts disagree')
    data={'status':'STRUCTURAL_QA_PASS_SOURCE_DATE_LIMITATION','graph_sha256':sha(graph),'nodes':len(G),'directed_edges':G.number_of_edges(),'graph_class':type(G).__name__,'crs':str(G.graph['crs']),'weak_components':len(components),'strong_components':nx.number_strongly_connected_components(G),'largest_component_sizes':sizes[:20],'isolated_nodes':nx.number_of_isolates(G),'length_m_min':min(lengths),'length_m_max':max(lengths),'invalid_or_nonpositive_lengths':invalid,'source_timestamps':timestamp_map,'mixed_date_sources':len(set(timestamp_map.values()))>1,'gpkg_counts':counts,'gpkg_layers':layers,'all_components_retained':True,'origin_component_assignments':'PENDING_APPROVED_TRACT_ORIGINS','candidate_component_assignments':'PENDING_REAL_ENTRANCE_POINTS','routing_feasibility':'NOT_ASSESSED','interpretation':'Component count alone is not a failure. Evaluate components used by actual origins and entrances, then quantify reachable and unreachable demand. No artificial or ferry links added.'}
    if sizes[:2]!=[284094,60334] or len(components)!=3225:raise ValueError('Component baseline drift')
    (out/'network_structural_qa.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(json.dumps(data,indent=2))
if __name__=='__main__':main()
