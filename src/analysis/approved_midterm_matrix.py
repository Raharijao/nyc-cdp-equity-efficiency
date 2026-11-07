"""Apply eight reviewed assignments, four approved holds, then gated directed costs.

Reuses the accepted October 25 inputs. No source cleaning, geometry repair,
crossing extraction, access-policy change, new network link or optimization.
Run from repository root; all persisted paths are project-relative.
"""
from pathlib import Path
import collections, gzip, hashlib, heapq, json, math, sqlite3, time
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
import networkx as nx
from pyproj import Transformer

BASE = Path('outputs/midterm_integration_2026-10-25')
REVIEW = Path('outputs/final_prematrix_review_2026-10-25')
OUT = Path('outputs/approved_midterm_matrix_2026-10-25')
CORE = Path('data/interim/core_66d52f0a53d01ca6')
NET = Path('data/interim/osm_snapshot_20261018T174221Z')

def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def dump(p, obj):
    Path(p).write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf-8')

def table(df, name):
    df.to_csv(OUT/'tables'/name, index=False, lineterminator='\n')

def reverse_costs(pred, seeds):
    """Reverse multi-source Dijkstra initialized with exact crossing offsets."""
    dist = {}; heap = []
    for n, offset in seeds:
        if offset < dist.get(n, math.inf):
            dist[n] = offset; heapq.heappush(heap, (offset, n))
    while heap:
        cost, v = heapq.heappop(heap)
        if cost != dist[v]: continue
        for u, length in pred[v]:
            new = cost + length
            if new < dist.get(u, math.inf):
                dist[u] = new; heapq.heappush(heap, (new, u))
    return dist

def main():
    started = time.monotonic()
    OUT.mkdir(exist_ok=True)
    for sub in ['tables', 'maps', 'evidence']: (OUT/sub).mkdir(exist_ok=True)
    if (OUT/'preliminary_walking_distance_m.npz').exists():
        raise RuntimeError('Matrix already exists: preserve it; inspect before a rerun.')
    qa = []
    def gate(name, passed, observed, phase='PRE_MATRIX'):
        qa.append({'phase': phase, 'check': name, 'status': 'PASS' if passed else 'FAIL', 'observed': str(observed)})
        pd.DataFrame(qa).to_csv(OUT/'data_quality_summary.csv', index=False)
        if not passed: raise RuntimeError(f'QA STOP: {name}: {observed}')

    protected = pd.read_csv(BASE/'tables/protected_inputs_verified_after.csv')
    baseline = json.loads((REVIEW/'evidence/accepted_baseline_checksums.json').read_text())
    reviewfiles = {p.as_posix(): sha(p) for p in REVIEW.rglob('*') if p.is_file() and p.suffix != '.pkl'}
    expected = {**dict(zip(protected.path, protected.sha256)), **baseline, **reviewfiles}
    before = [{'path': p, 'sha256_expected': h, 'sha256_observed': sha(p)} for p,h in expected.items()]
    table(pd.DataFrame(before), 'input_checksums_before.csv')
    gate('protected_inputs_and_accepted_baseline_unchanged_before', all(r['sha256_expected']==r['sha256_observed'] for r in before), f'{len(protected)} protected; {len(baseline)} accepted baseline; {len(reviewfiles)} review artifacts')
    dump(OUT/'evidence/input_checksums.json', expected)
    crs = json.loads((REVIEW/'crs_verification.json').read_text())
    gate('active_CSV_source_CRS_resolved', crs['current_tract_and_parks_csv_crs_gate']=='RESOLVED_WITH_DOCUMENTED_EXPORT_VERIFICATION' and crs['exact_coordinate_samples']==20, 'EPSG:4326 longitude/latitude -> EPSG:32618; 20/20 exact official coordinate samples; no coordinate correction')
    dump(OUT/'evidence/crs_verification.json', crs)

    print('Verify exact primary arcs against frozen edge lengths and approved restrictions', flush=True)
    policy = pd.read_csv(BASE/'tables/directed_arc_restriction_adjudication.csv')
    held = {(int(r.u),int(r.v),int(r.key)) for r in policy.itertuples() if r.derived_state in ['EXCLUDE','AMBIGUOUS_HOLD']}
    private = {(int(r.u),int(r.v),int(r.key)) for r in policy.itertuples() if r.exact_simplified_foot_private}
    source = {}
    with sqlite3.connect('file:'+ (NET/'nyc_walk.gpkg').as_posix()+'?mode=ro', uri=True) as con:
        for u,v,k,length in con.execute('select u,v,key,length from edges'):
            if (u,v,k) not in held: source[(u,v,k)] = float(length)
        frozen_nodes = {int(n): (float(x),float(y)) for n,x,y in con.execute('select osmid,x,y from nodes')}
    G = nx.DiGraph(); coords = {}; retained = set(); graph_crs = None
    ns = '{http://graphml.graphdrawing.org/xmlns}'
    with gzip.open(BASE/'routing_view/primary_walk.graphml.gz','rb') as f:
        for event, el in ET.iterparse(f, events=['end']):
            if el.tag == ns+'node':
                d={c.attrib['key']:c.text for c in el}; n=int(el.attrib['id'])
                coords[n]=(float(d['x']),float(d['y'])); G.add_node(n); el.clear()
            elif el.tag == ns+'edge':
                d={c.attrib['key']:c.text for c in el}; u=int(el.attrib['source']); v=int(el.attrib['target']); k=int(d['k']); length=float(d['l'])
                assert math.isfinite(length) and length>=0
                assert (u,v,k) not in retained
                assert (u,v,k) in source and math.isclose(source.pop((u,v,k)),length,rel_tol=0,abs_tol=1e-9)
                retained.add((u,v,k))
                if not G.has_edge(u,v) or length<G[u][v]['length']: G.add_edge(u,v,length=length)
                el.clear()
            elif el.tag == ns+'data' and el.attrib.get('key')=='crs': graph_crs=el.text
    coord_error=max(abs(xy[i]-frozen_nodes[n][i]) for n,xy in coords.items() for i in [0,1])
    gate('exact_primary_graph_no_added_or_changed_arcs', not source and len(retained)==1088860 and set(coords)==set(frozen_nodes) and coord_error<1e-12 and graph_crs=='EPSG:4326', f'{len(coords)} preserved nodes; max GPKG/GraphML float serialization difference {coord_error:.3g} degrees; {len(retained)} unchanged directed arcs; parallel arcs reduced by minimum length for computation only')
    gate('private_and_held_arcs_absent', len(private)==498 and not (retained & (held|private)), f'498 foot=private arcs excluded; {len(held)} total EXCLUDE/AMBIGUOUS_HOLD arcs absent; approved same-source overrides preserved')
    del source, frozen_nodes
    components = list(nx.weakly_connected_components(G))
    cm = {n: cid for c in components for cid in [min(c)] for n in c}
    sizes = {min(c):len(c) for c in components}
    scc = list(nx.strongly_connected_components(G))
    sm = {n: cid for c in scc for cid in [min(c)] for n in c}
    table(pd.DataFrame([{'component_id':min(c),'nodes':len(c),'strong_components':len({sm[n] for n in c})} for c in components]), 'primary_component_summary.csv')
    del components,scc
    trans = Transformer.from_crs(4326,32618,always_xy=True)
    nodegeom = {n:shapely.Point(*trans.transform(*xy)) for n,xy in coords.items()}

    o = pd.read_csv(BASE/'tables/integrated_tract_origin_and_cohort_audit.csv',dtype={'GEOID':str,'origin_node':'Int64','original_nearest_node':'Int64'}).set_index('GEOID',drop=False)
    o['baseline_origin_node']=o.origin_node.copy()
    for col in ['origin_status','pos_to_origin_m','original_to_assigned_node_m','origin_changed','component_id','component_nodes','preliminary_matrix_eligible','principal_model_eligible','exclusion_or_block_reason']:
        o['baseline_'+col]=o[col].copy()
    o['reviewed_correction_applied']=False; o['correction_basis']=''
    changes=pd.read_csv(REVIEW/'tables/eight_proposed_node_reassignments_FOR_APPROVAL.csv',dtype={'GEOID':str})
    four=pd.read_csv(REVIEW/'tables/four_cases_remaining_after_eight_HYPOTHETICAL_approvals.csv',dtype={'GEOID':str})
    assert len(changes)==8 and changes.E_TOTPOP.sum()==37964 and len(four)==4 and four.E_TOTPOP.sum()==11576
    for r in changes.itertuples():
        assert o.loc[r.GEOID,'baseline_origin_node']==r.selected_node
        o.loc[r.GEOID,'origin_node']=int(r.proposed_node)
        o.loc[r.GEOID,'origin_status']='APPROVED_REVIEWED_CORRECTION'
        o.loc[r.GEOID,'reviewed_correction_applied']=True
        o.loc[r.GEOID,'correction_basis']=r.basis
    temporary_reasons={
        '36081066401':'MIDTERM_ORIGIN_ENVELOPE_ROSEDALE_449_2M',
        '36047016400':'MIDTERM_ORIGIN_ENVELOPE_FORT_HAMILTON_384_7M_PRIVATE_RESTRICTION_RETAINED',
        '36085029102':'MIDTERM_ORIGIN_ENVELOPE_STATEN_ISLAND_337_9M',
        '36081152901':'MIDTERM_LOCAL_PATH_COMPONENT_NO_SCREENED_VALIDATED_CANDIDATE_ACCESS'}
    o['midterm_temporary_exclusion']=o.GEOID.isin(temporary_reasons)
    o['revisit_for_final_analysis']=o.midterm_temporary_exclusion | o.GEOID.eq('36047033600')
    o['physically_unreachable_claim']=False
    o['model_exclusion_reason']='INCLUDED'
    o.loc[o.GEOID.isin(temporary_reasons),'model_exclusion_reason']=o.GEOID.map(temporary_reasons)
    o.loc[o.GEOID.eq('36047033600'),'model_exclusion_reason']='SEA_GATE_ACCESS_REVIEW'
    o.loc[o.E_TOTPOP.gt(0)&(o.RPL_THEMES.isna()|~o.RPL_THEMES.between(0,1)),'model_exclusion_reason']='MISSING_SVI_RANK_COMMON_COHORT'
    o.loc[o.E_TOTPOP.eq(0),'model_exclusion_reason']='ZERO_POPULATION'
    o.loc[o.E_TOTPOP.isna(),'model_exclusion_reason']='NO_PRIMARY_POPULATION_OR_SVI_RECORD'
    o['principal_model_eligible']=o.model_exclusion_reason.eq('INCLUDED')
    o['preliminary_matrix_eligible']=o.principal_model_eligible
    o['model_A_eligible']=o.principal_model_eligible; o['model_B_eligible']=o.principal_model_eligible
    o['exclusion_or_block_reason']=o.model_exclusion_reason.where(~o.principal_model_eligible,'')
    o['exclusion_or_block_class']=np.where(o.principal_model_eligible,'APPROVED_PRELIMINARY_COMMON_COHORT','DOCUMENTED_MODEL_EXCLUSION')
    t=pd.read_csv(CORE/'tract_svi_join.csv',dtype={'GEOID':str})
    tg=gpd.GeoDataFrame(t[['GEOID','NTAName']].copy(),geometry=shapely.from_wkt(t.the_geom),crs=4326).to_crs(32618).set_index('GEOID')
    origin_rows=[]
    for r in o.itertuples():
        geom=tg.loc[r.GEOID].geometry
        big=max(geom.geoms,key=lambda x:x.area) if geom.geom_type=='MultiPolygon' else geom
        pos=big.representative_point(); n=int(r.origin_node) if pd.notna(r.origin_node) else None
        point=nodegeom[n] if n is not None else None
        distance=pos.distance(point) if point is not None else math.nan
        inside=big.covers(point) if point is not None else False
        active=n is not None and G.degree(n)>0
        o.loc[r.GEOID,'pos_to_origin_m']=distance; o.loc[r.GEOID,'inside_largest_polygon']=inside
        o.loc[r.GEOID,'component_id']=cm[n] if n is not None else np.nan
        o.loc[r.GEOID,'component_nodes']=sizes[cm[n]] if n is not None else np.nan
        o.loc[r.GEOID,'original_to_assigned_node_m']=nodegeom[int(r.original_nearest_node)].distance(point) if point is not None else np.nan
        o.loc[r.GEOID,'origin_changed']=n is not None and n!=int(r.original_nearest_node)
        origin_rows.append({'GEOID':r.GEOID,'origin_node':n,'conceptual_x_32618':pos.x,'conceptual_y_32618':pos.y,'node_x_32618':point.x if point else np.nan,'node_y_32618':point.y if point else np.nan,'inside_largest_polygon':inside,'pos_to_node_m':distance,'active_primary_node':active,'component_id':cm[n] if n else None,'component_nodes':sizes[cm[n]] if n else None,'strong_component_id':sm[n] if n else None,'included':r.principal_model_eligible})
    oq=pd.DataFrame(origin_rows); iq=oq.loc[oq.included]
    gate('one_approved_in_polygon_origin_per_included_tract', len(iq)==2226 and iq.GEOID.is_unique and iq.origin_node.notna().all() and iq.inside_largest_polygon.all() and iq.pos_to_node_m.le(250+1e-7).all() and iq.active_primary_node.all(), f'{len(iq)} origins; maximum point-on-surface displacement {iq.pos_to_node_m.max():.6f} m')
    changed=o.origin_node.ne(o.baseline_origin_node).fillna(False)
    gate('only_eight_reviewed_assignments_changed', set(o.loc[changed,'GEOID'])==set(changes.GEOID) and all(int(o.loc[r.GEOID,'origin_node'])==r.proposed_node for r in changes.itertuples()) and all(math.isclose(o.loc[r.GEOID,'pos_to_origin_m'],r.pos_distance_m,abs_tol=1e-6) for r in changes.itertuples()), '8 exact reviewed assignments; original nearest and baseline assignments retained; no candidate input in selection')
    gate('master_rows_and_common_population_reconcile', len(o)==2325 and o.GEOID.is_unique and o.loc[o.principal_model_eligible,'E_TOTPOP'].sum()==8594727 and o.E_TOTPOP.sum()==8622467 and o.model_A_eligible.equals(o.model_B_eligible), '2325 retained; 2226 modeled / 8594727 residents; 99 excluded / 27740 known residents plus one unknown-population record; A/B identical')
    table(oq,'origin_geometry_and_component_QA.csv')

    p=pd.read_csv(BASE/'tables/all_property_screen_and_access.csv')
    parks=p.loc[p.preliminary_candidate_routable].sort_values('park_property_id').reset_index(drop=True)
    pg=gpd.read_file(BASE/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry')
    cp=gpd.read_file(BASE/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='routable_property_crossing_proxies')
    cp=cp.loc[cp.park_property_id.isin(parks.park_property_id)].copy()
    pgeom=pg.set_index('park_property_id').geometry
    seeds={pid:{} for pid in parks.park_property_id}; errors=[]
    for r in cp.itertuples():
        if r.status!='PROVISIONAL_QA_PASS' or bool(r.proxy_official): errors.append((r.proxy_id,'NOT_APPROVED_PROXY'))
        if r.geometry.distance(pgeom.loc[r.park_property_id].boundary)>0.001: errors.append((r.proxy_id,'NOT_ON_PROPERTY_BOUNDARY'))
        for end,flag in [('u',r.can_approach_from_u),('v',r.can_approach_from_v)]:
            if not flag: continue
            n=int(getattr(r,'anchor_'+end)); offset=float(getattr(r,'anchor_'+end+'_offset_m'))
            if n not in G or G.degree(n)==0 or not math.isfinite(offset) or offset<0: errors.append((r.proxy_id,'INVALID_ANCHOR'))
            if r.kind=='EDGE_INTERIOR':
                arc=(int(r.u),int(r.v),int(r.key)) if end=='u' else (int(r.v),int(r.u),int(r.key))
                if arc not in retained: errors.append((r.proxy_id,'APPROACH_ARC_NOT_RETAINED'))
                expected_offset=r.edge_frozen_length_m*r.station_m_projected/r.edge_geometry_length_m
                if end=='v': expected_offset=r.edge_frozen_length_m-expected_offset
                if not math.isclose(offset,expected_offset,abs_tol=1e-7): errors.append((r.proxy_id,'OFFSET_MISMATCH'))
            elif r.kind=='EXISTING_SHARED_NODE':
                if offset!=0 or n not in [int(r.u),int(r.v)]: errors.append((r.proxy_id,'INVALID_SHARED_NODE'))
            else: errors.append((r.proxy_id,'UNKNOWN_CROSSING_KIND'))
            seeds[r.park_property_id][n]=min(offset,seeds[r.park_property_id].get(n,math.inf))
    table(pd.DataFrame(errors,columns=['proxy_id','exception']), 'candidate_proxy_QA_exceptions.csv')
    gate('exact_approved_candidate_universe_and_proxies', len(parks)==431 and p.attribute_eligible.sum()==629 and len(cp)==4224 and not errors and all(seeds.values()) and parks.park_property_id.is_unique and parks.attribute_eligible.all() and parks.acres_reported.ge(1).all() and pgeom.loc[parks.park_property_id].is_valid.all(), f'629 attribute eligible; 431 routable; 198 no-proxy exclusions; {len(cp)} validated crossings; {len(errors)} exceptions')
    anchors={n for s in seeds.values() for n in s}; reach=set(anchors); q=collections.deque(anchors)
    while q:
        for n in G.predecessors(q.popleft()):
            if n not in reach: reach.add(n); q.append(n)
    o['finite_route_to_candidate']=[pd.notna(n) and int(n) in reach for n in o.origin_node]
    gate('directed_reachability_exact_final_cohort', o.loc[o.principal_model_eligible,'finite_route_to_candidate'].all(), f'{o.loc[o.principal_model_eligible,"finite_route_to_candidate"].sum()} of 2226 origins reach >=1 screened candidate; no included unresolved origins')
    table(o.reset_index(drop=True),'integrated_tract_origin_and_cohort_audit.csv')
    audit=o.loc[o.reviewed_correction_applied].copy(); audit['approval_date']='2026-10-25'
    table(audit.reset_index(drop=True),'eight_approved_origin_corrections.csv')
    f=o.loc[o.midterm_temporary_exclusion].reset_index(drop=True).merge(four[['GEOID','NTAName','reason_no_approved_finite_route','nearest_baseline_acceptable_distance_m']],on='GEOID',validate='one_to_one')
    table(f,'four_midterm_temporary_exclusions.csv')
    table(o.loc[~o.principal_model_eligible].reset_index(drop=True),'all_excluded_tracts.csv')
    accounting=o.groupby(['model_exclusion_reason','borough'],dropna=False).agg(tracts=('GEOID','size'),known_population=('E_TOTPOP','sum'),unknown_population_records=('E_TOTPOP',lambda s:int(s.isna().sum()))).reset_index()
    table(accounting,'population_accounting_by_reason_borough.csv')
    table(p,'all_property_screen_and_access.csv')
    table(p.loc[p.attribute_eligible&~p.preliminary_candidate_routable], '198_attribute_eligible_no_proxy_properties.csv')
    origins=o.loc[o.principal_model_eligible].reset_index(drop=True).sort_values('GEOID').reset_index(drop=True)
    origins.insert(0,'row_index',np.arange(len(origins))); parks.insert(0,'column_index',np.arange(len(parks)))
    table(origins,'tract_index.csv'); table(parks,'candidate_property_index.csv')
    # Preserve every original integrated column and append the final audit by GEOID.
    master=t.merge(o.reset_index(drop=True),on='GEOID',how='left',validate='one_to_one',suffixes=('', '_midterm_audit'))
    master.to_csv(OUT/'integrated_master_with_midterm_flags.csv.gz',index=False)
    # Map inputs are derived views, all in approved meter CRS.
    spatial=tg.join(o.drop(columns='GEOID'),how='left')
    spatial.reset_index().to_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='all_tracts_with_cohort_flags',driver='GPKG')
    origin_geo=gpd.GeoDataFrame(origins.copy(),geometry=[nodegeom[int(n)] for n in origins.origin_node],crs=32618)
    origin_geo.to_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='modeled_origins')
    pg.loc[pg.park_property_id.isin(parks.park_property_id)].to_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='routable_candidate_properties')
    cp.to_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='validated_access_proxies')
    config={'status':'APPROVED_MIDTERM_ONLY','approval_date':'2026-10-25','base_configuration':(BASE/'approved_configuration.json').as_posix(),'base_configuration_sha256':sha(BASE/'approved_configuration.json'),'working_crs':'EPSG:32618','graph_crs':'EPSG:4326','primary_graph':(BASE/'routing_view/primary_walk.graphml.gz').as_posix(),'primary_graph_sha256':sha(BASE/'routing_view/primary_walk.graphml.gz'),'frozen_source_graph':(NET/'nyc_walk.graphml').as_posix(),'frozen_source_sha256':sha(NET/'nyc_walk.graphml'),'eight_assignments':{r.GEOID:int(r.proposed_node) for r in changes.itertuples()},'four_temporary_exclusions':temporary_reasons,'scope':'Exact eight reviewed alternatives only; no global replacement of other origins','origin_selection':'Reviewed candidate-independent selection inside largest polygon, <=250 m from point-on-surface','cost':'min over validated directed approaches of shortest network length from origin to anchor plus exact source-edge boundary offset','units':'meters','off_network_origin_connector_included':False,'unreachable_pair_representation':'+inf; never zero or arbitrary penalty','optimization_run':False,'models_A_and_B':'Identical row keys, column keys, distance values and exclusion flags; no model weights chosen here'}
    dump(OUT/'approved_configuration.json',config)
    pd.DataFrame(qa).to_csv(OUT/'pre_matrix_quality_summary.csv',index=False)

    print('PRE-MATRIX QA PASS. Build 2226 x 431 directed property-minimum distance matrix.',flush=True)
    pred={v:[(u,float(a['length'])) for u,a in G.pred[v].items()] for v in G}
    matrix=np.full((len(origins),len(parks)),np.inf,dtype=np.float64)
    for j,pid in enumerate(parks.park_property_id):
        d=reverse_costs(pred,list(seeds[pid].items()))
        matrix[:,j]=[d.get(int(n),math.inf) for n in origins.origin_node]
        if j%10==0 or j==len(parks)-1: print(f'Properties {j+1}/{len(parks)}; elapsed {time.monotonic()-started:.1f}s',flush=True)
    del pred
    finite=np.isfinite(matrix)
    gate('matrix_values_and_row_reachability', matrix.shape==(2226,431) and not np.isnan(matrix).any() and not (matrix<0).any() and finite.any(axis=1).all(), f'{finite.sum()} finite; {(~finite).sum()} nonfinite; zero rows without finite candidate', 'POST_MATRIX')

    # Independent validation uses forward NetworkX single-source distances and
    # minimizes over all property anchors, rather than the reverse implementation.
    selected=set(changes.GEOID)
    for borough,group in origins.groupby('borough'): selected.update(group.GEOID.iloc[[0,len(group)//2,-1]])
    comparisons=[]
    for geoid in sorted(selected):
        row=int(origins.index[origins.GEOID.eq(geoid)][0]); n=int(origins.loc[row,'origin_node'])
        forward=nx.single_source_dijkstra_path_length(G,n,weight='length')
        expected_cost=np.array([min((forward.get(a,math.inf)+offset for a,offset in seeds[pid].items()),default=math.inf) for pid in parks.park_property_id])
        both=np.isfinite(expected_cost)&finite[row]
        error=float(np.abs(expected_cost[both]-matrix[row,both]).max()) if both.any() else 0
        comparisons.append({'GEOID':geoid,'origin_node':n,'properties_checked':431,'finite_mask_matches':bool(np.array_equal(np.isfinite(expected_cost),finite[row])),'maximum_absolute_error_m':error})
    table(pd.DataFrame(comparisons),'independent_forward_routing_validation.csv')
    gate('independent_forward_vs_reverse_routes', all(r['finite_mask_matches'] and r['maximum_absolute_error_m']<1e-6 for r in comparisons), f'{len(comparisons)} origins x 431 properties; all eight corrections and all boroughs; max error {max(r["maximum_absolute_error_m"] for r in comparisons):.3g} m','POST_MATRIX')
    print('Independent route validation complete',flush=True)
    # Explain infinities without dropping either demand or candidate keys.
    blocks=[]
    for cid,group in origins.groupby('component_id'):
        idx=group.index.to_numpy(); pc={pid:sorted({cm[a] for a in seeds[pid]}) for pid in parks.park_property_id}
        for j,pid in enumerate(parks.park_property_id):
            non=int((~finite[idx,j]).sum())
            if non: blocks.append({'origin_component_id':int(cid),'origin_component_nodes':sizes[int(cid)],'origin_tracts':len(group),'candidate':pid,'candidate_anchor_components':';'.join(map(str,pc[pid])),'nonfinite_cells':non,'reason':'DISJOINT_WEAK_COMPONENTS' if int(cid) not in pc[pid] else 'DIRECTED_UNREACHABILITY_REQUIRES_REVIEW'})
    table(pd.DataFrame(blocks),'nonfinite_component_property_blocks.csv')
    gate('nonfinite_pairs_explained', all(r['reason']=='DISJOINT_WEAK_COMPONENTS' for r in blocks), f'{sum(r["nonfinite_cells"] for r in blocks)} cross-component cells; no unexplained within-component route failures','POST_MATRIX')
    rowstats=origins[['row_index','GEOID','borough','E_TOTPOP','RPL_THEMES','origin_node','component_id']].copy()
    rowstats['finite_candidates']=finite.sum(axis=1);rowstats['nonfinite_candidates']=(~finite).sum(axis=1)
    rowstats['nearest_candidate_m']=matrix.min(axis=1);rowstats['nearest_GISPROPNUM']=parks.park_property_id.to_numpy()[matrix.argmin(axis=1)]
    table(rowstats,'tract_distance_diagnostics.csv')
    colstats=parks.copy();colstats['reachable_modeled_tracts']=finite.sum(axis=0)
    colstats['reachable_modeled_population']=(finite*origins.E_TOTPOP.to_numpy()[:,None]).sum(axis=0)
    table(colstats,'candidate_distance_diagnostics.csv')
    table(colstats.loc[colstats.reachable_modeled_tracts.eq(0)],'candidates_without_modeled_demand.csv')
    arr=matrix[finite]; nearest=matrix.min(axis=1)
    def stats(a):
        return {'min':float(a.min()),'median':float(np.median(a)),'mean':float(a.mean()),'p90':float(np.quantile(a,.9)),'p95':float(np.quantile(a,.95)),'p99':float(np.quantile(a,.99)),'max':float(a.max())}
    imax,jmax=np.unravel_index(np.argmax(np.where(finite,matrix,-1)),matrix.shape)
    path=OUT/'preliminary_walking_distance_m.npz'
    np.savez_compressed(path,distance_m=matrix,GEOID=origins.GEOID.to_numpy(dtype=str),GISPROPNUM=parks.park_property_id.to_numpy(dtype=str))
    with np.load(path,allow_pickle=False) as check:
        equal=np.array_equal(matrix,check['distance_m']) and np.array_equal(check['GEOID'],origins.GEOID.to_numpy(dtype=str)) and np.array_equal(check['GISPROPNUM'],parks.park_property_id.to_numpy(dtype=str))
    gate('matrix_roundtrip_and_keys',equal,'NPZ float64 distances and exact sorted string keys; CSV indices are zero-based','POST_MATRIX')
    after=[{'path':p,'sha256_expected':h,'sha256_observed':sha(p)} for p,h in expected.items()]
    table(pd.DataFrame(after),'input_checksums_after.csv')
    gate('protected_raw_frozen_source_baseline_and_review_unchanged_after',all(r['sha256_expected']==r['sha256_observed'] for r in after),f'{len(expected)} checked input artifacts unchanged','POST_MATRIX')
    metadata={'status':'READY FOR PRELIMINARY P-MEDIAN MODELING','provisional':True,'shape':list(matrix.shape),'modeled_tracts':len(origins),'modeled_population':int(origins.E_TOTPOP.sum()),'attribute_eligible_properties':629,'routable_candidates':431,'no_proxy_properties':198,'validated_proxies':len(cp),'total_cells':int(matrix.size),'finite_cells':int(finite.sum()),'nonfinite_cells':int((~finite).sum()),'included_origins_without_finite_candidate':0,'candidates_without_modeled_demand':int((finite.sum(axis=0)==0).sum()),'finite_pair_distances_m':stats(arr),'nearest_candidate_distances_m':stats(nearest),'maximum_finite_pair':{'GEOID':origins.GEOID.iloc[imax],'GISPROPNUM':parks.park_property_id.iloc[jmax],'meters':float(matrix[imax,jmax])},'population_weighted_mean_nearest_m':float(np.average(nearest,weights=origins.E_TOTPOP)),'units':'meters','excluded_tracts':int((~o.principal_model_eligible).sum()),'excluded_known_population':int(o.loc[~o.principal_model_eligible,'E_TOTPOP'].sum()),'excluded_unknown_population_records':int(o.loc[~o.principal_model_eligible,'E_TOTPOP'].isna().sum()),'eight_corrected_population':37964,'four_temporary_hold_population':11576,'source_crs_gate':'RESOLVED','model_A_model_B_identical_universe':True,'matrix_sha256':sha(path),'primary_graph_sha256':config['primary_graph_sha256'],'network_nodes':G.number_of_nodes(),'primary_directed_arcs':len(retained),'weak_components':len(sizes),'strong_components':len(set(sm.values())),'origin_components':sorted({int(c) for c in origins.component_id}),'independent_validation_origin_count':len(comparisons),'elapsed_seconds':round(time.monotonic()-started,2),'optimization_run':False}
    dump(OUT/'matrix_metadata.json',metadata)
    print(json.dumps(metadata,indent=2),flush=True)

if __name__=='__main__': main()
