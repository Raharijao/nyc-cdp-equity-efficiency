from pathlib import Path
import json,hashlib,html,shutil,sqlite3,sys,platform,argparse
import pandas as pd,numpy as np,shapely,geopandas as gpd,networkx as nx,pyproj
from PIL import Image,ImageOps,ImageDraw
parser=argparse.ArgumentParser(description='Package provisional Approach A QA without approving research policies');parser.add_argument('--root',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();root=args.root;out=args.out;old=root/'outputs/integration_diagnostics_2026-10-19'
summary=json.loads((out/'diagnostic_summary.json').read_text(encoding='utf-8'));orig=pd.read_csv(out/'tables/origin_connectivity_QA_SUPERSET_ALL_TRACTS.csv',dtype={'GEOID':str});routes=pd.read_csv(out/'tables/sample_routes_and_no_path_cases.csv',dtype={'GEOID':str});props=pd.read_csv(out/'tables/property_access_coverage_QA_SUPERSET.csv');cross=pd.read_csv(out/'tables/ALL_boundary_intersections_PROVISIONAL.csv');lc=orig.loc[orig.method.eq('largest_component_point_on_surface')];cent=orig.loc[orig.method.eq('centroid')]
permissions=pd.read_csv(out/'tables/frozen_graph_permission_tag_inventory.csv');restricted=pd.read_csv(out/'tables/sample_route_restricted_edges.csv');private_edges=int(permissions.loc[permissions.foot.eq('private'),'directed_edges'].sum());permission_edges=int(permissions.loc[permissions.permission_review_reason.fillna('').ne(''),'directed_edges'].sum())
inside=pd.read_csv(out/'tables/sample_origin_inside_property_review.csv');inside_count=int((inside.diagnostic_origin_inside_target|inside.network_origin_node_inside_target).sum())
assert len(lc)==len(cent)==2325 and lc.GEOID.is_unique and cent.GEOID.is_unique
assert (routes.status.eq('PATH_FOUND').sum()>=10) and routes.loc[routes.status.eq('PATH_FOUND'),'borough'].nunique()==5
assert len(lc.loc[lc.E_TOTPOP.gt(0)&lc.RPL_THEMES.isna()])==11
assert '36085990100' in set(lc.GEOID)
finite=routes.multi_access_distance_m.notna()&routes.single_access_distance_m.notna();assert (routes.loc[finite,'multi_access_distance_m']<=routes.loc[finite,'single_access_distance_m']+1e-6).all()
for name in ['eleven_populated_missing_rank_tracts.csv','unmatched_tract_36085990100.csv']:shutil.copy2(old/'tables'/name,out/'tables'/name)
for name in ['typecategory_inventory.csv','subcategory_inventory.csv','jurisdiction_inventory.csv','subcategory_by_borough.csv','jurisdiction_by_borough.csv','acreage_extremes.csv']:
    shutil.copy2(old/'tables'/name,out/'tables'/name)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
repair_reuse=[]
for file in (old/'maps/geometry_repairs').glob('*.png'):
    assert sha(file)==sha(out/'maps/geometry_repairs'/file.name)
    repair_reuse.append({'file':file.name,'source_sha256':sha(file),'copied_sha256':sha(out/'maps/geometry_repairs'/file.name),'exact_reuse':True})
pd.DataFrame(repair_reuse).to_csv(out/'tables/repair_map_exact_reuse.csv',index=False)
art=json.loads((root/'docs/current_artifacts.json').read_text(encoding='utf-8'));net=root/art['preferred_network_gpkg']
with sqlite3.connect('file:'+net.as_posix()+'?mode=ro',uri=True) as c:declared=c.execute('select table_name,srs_id from gpkg_geometry_columns').fetchall()
assert all(srs==4326 for _,srs in declared)
pd.DataFrame([{'input':art['preferred_network_gpkg']+':'+layer,'declared_crs':'EPSG:'+str(srs),'provenance':'frozen GeoPackage geometry metadata'} for layer,srs in declared]+[{'input':'prepared Parks and tract WKT CSVs','declared_crs':'NO_NATIVE_CRS_DECLARATION','provenance':'EPSG:4326 coordinate interpretation retained; source verification PENDING'},{'input':'this QA working geometries','declared_crs':'EPSG:32618','provenance':'project lead approved 2026-10-19'}]).to_csv(out/'tables/declared_crs_inventory.csv',index=False)
lc_no=lc.loc[~lc.has_any_QA_superset_access_in_component];pos_no=lc_no.loc[lc_no.E_TOTPOP.gt(0)];common=lc.E_TOTPOP.gt(0)&lc.RPL_THEMES.ge(0)&lc.RPL_THEMES.le(1);detours=routes.loc[routes.route_straight_ratio.gt(3)];no_path=routes.loc[~routes.status.eq('PATH_FOUND')]
q=[]
def gate(name,status,observed,exception):q.append({'check':name,'status':status,'observed':observed,'exception_or_evidence':exception})
gate('Immutable raw and frozen inputs','PASS',str(len(pd.read_csv(out/'tables/immutable_input_verification.csv')))+' checksummed files match before/after','tables/immutable_input_verification.csv')
gate('Prepared property/tract identities preserved','PASS','2061 properties; 2325 tracts per origin method','tables/origin_comparison_ALL_TRACTS_PROVISIONAL.csv')
gate('Approved working CRS','PASS','EPSG:32618 meters; frozen network declares EPSG:4326','tables/declared_crs_inventory.csv')
gate('Source CSV CRS provenance','PENDING','WKT lon/lat interpretation has no independently verified source CRS','tables/declared_crs_inventory.csv')
gate('Five-borough network coverage','PASS','355750 nodes; 1097026 directed edges; 3216 components','tables/graph_borough_coverage.csv')
gate('Reciprocal endpoint-pair cost equivalence','PASS','Parallel keys differ; reverse length multisets pass 1e-8 m tolerance','reciprocity_check.json')
gate('All original property geometries usable','FAIL','14 invalid held out; no repairs accepted','tables/property_geometry_holdouts.csv')
gate('Repair proposal review package','PASS','14 exact-reused map panels; 14 proposed valid geometries; decisions remain pending','tables/park_geometry_review_DECISIONS_PENDING.csv')
gate('Candidate eligibility filter','PENDING','No approved filter; only acreage-only category/borough counts reported','tables/parks_category_borough_ACREAGE_ONLY.csv')
gate('All properties have a screened boundary proxy','FAIL',str(summary['property_superset_without_passed_proxy'])+' of 2061 have no provisional pass (includes geometry holdouts); not an eligibility conclusion','tables/property_access_coverage_QA_SUPERSET.csv')
gate('Crossing screen rejects ambiguous intersections','PASS',json.dumps(summary['crossing_status_counts']),'tables/crossing_exceptions.csv')
gate('Property-specific access acceptance','PENDING','Computationally screened proxies need project acceptance; incomplete barrier/permission evidence','tables/crossing_visual_review_samples.csv')
gate('Origin rule and connector validation','PENDING',f'LC snaps >250m: {int(lc.snap_over_250m.sum())}; centroid outside tract: {int(cent.origin_outside_polygon.sum())}','tables/origin_exceptions.csv')
gate('Universal provisional origin-to-access reachability','FAIL',f'{len(lc_no)} LC origins, including {len(pos_no)} populated, have no proxy in their component even in QA superset','tables/demand_components_without_QA_superset_access.csv')
gate('No missing-rank/unmatched tract silently dropped','PASS','11 populated missing-rank and unmatched 36085990100 retained','tables/eleven_populated_missing_rank_tracts.csv; tables/unmatched_tract_36085990100.csv')
gate('Geographically diverse sample routes','PASS',f'{int(routes.status.eq("PATH_FOUND").sum())} successes across five boroughs; {len(no_path)} explicit no-path controls/cases','tables/sample_routes_and_no_path_cases.csv')
gate('Single-access sensitivity bound','PASS',f'{int(finite.sum())} finite comparisons: multi <= single','tables/sample_routes_and_no_path_cases.csv')
gate('Sample route restriction tags','PASS' if restricted.empty else 'FAIL',f'{len(restricted)} restricted-tag edge uses in the ten sampled graph paths; absence in samples is not graph-wide clearance','tables/sample_route_restricted_edges.csv')
gate('Graph-wide pedestrian restriction policy','PENDING',f'{private_edges} directed arcs exactly foot=private; {permission_edges} arcs have foot/access restriction review flags, including possible foot overrides','tables/frozen_graph_permission_tag_inventory.csv')
gate('Origins within target property interpretation','PENDING' if inside_count else 'PASS',f'{inside_count} samples have origin or snapped node inside the target property; boundary-proxy costs do not imply an interior station or zero-cost access','tables/sample_origin_inside_property_review.csv')
gate('Final matrix/model readiness','PENDING','Eligibility, spatial provenance/access/origin gates and cohort/disconnect decisions outstanding','implementation_report.md')
pd.DataFrame(q).to_csv(out/'data_quality_summary.csv',index=False)
(out/'data_quality_summary.json').write_text(json.dumps(q,indent=2),encoding='utf-8')
fails=[x for x in q if x['status']=='FAIL'];missingpop=lc.loc[lc.E_TOTPOP.gt(0)&lc.RPL_THEMES.isna(),'E_TOTPOP'].sum()
text=f'''# Approach A spatial QA — implementation report, October 19, 2026

Approach A and EPSG:32618 were recorded as approved in the project decision log. The implementation tests shortest walking-network distance to screened pedestrian path–property boundary proxies and a fixed single-access sensitivity. Candidate eligibility remains unapproved. No final candidate/demand core, accessibility matrix, optimization, download, source replacement, graph connection, commit or push was performed.

## Outputs generated

- Acreage-only category-by-borough profile and three site-distribution maps: **0.5 acre = 1,137; 1 acre = 864; 2 acres = 518**. All 2,061 properties remain the QA denominator. ACRES means total property acreage. No category-based eligibility count is reported.
- Both diagnostic origins for **2,325 tracts**, with multipart, containment, displacement, snap and component exception files. Existing largest-component point-on-surface coordinates were reused; no origin was replaced.
- Complete graph component-size table and five-borough node coverage. Frozen graph: **355,750 nodes, 1,097,026 directed edges, 3,216 components**. Components are descriptive, not a failure by count. Largest components have 284,152 and 60,334 nodes.
- **{len(cross):,} boundary-intersection diagnostic records**: {json.dumps(summary['crossing_status_counts'])}. **{summary['passed_proxy_properties']:,} properties** have at least one computationally screened proxy in the all-properties QA superset. Full crossing evidence, review/reject exceptions, per-property coverage, fixed single-access selection and provisional GeoPackage are included.
- **{int(routes.status.eq('PATH_FOUND').sum())} successful route examples across all five boroughs**, with multi/single distances, {len(no_path)} explicit no-path cases/controls, ten route maps, and crossing-detail maps. Costs start at provisional graph origin nodes; origin-to-node straight displacement is excluded because it is not validated walking access.
- All **14 existing geometry-repair maps and diagnostics** reused with matching hashes. No source/proposed geometries were replaced or accepted.
- [Data-quality summary](data_quality_summary.csv), [map gallery](map_gallery.html), [method details](methodology_PROVISIONAL.md), and input checksums.

## Major anomalies and practical limits

- **14 original property geometries are invalid** and held out. Review their before/after maps and diagnostics; validity of a repair does not by itself authorize its use.
- **{summary['property_superset_without_passed_proxy']:,} properties lack a passed proxy**, including the geometry holdouts. This may reflect no crossing, excluded/ambiguous tags, geometry alignment, incomplete OSM paths or real access limitations. It does not establish eligibility or physical inaccessibility. Property-level exceptions are preserved.
- Largest-component origins: **{int(lc.snap_over_100m.sum())} snaps >100 m; {int(lc.snap_over_250m.sum())} >250 m**. Centroids: **{int(cent.origin_outside_polygon.sum())} outside their tract**, {int(cent.snap_over_250m.sum())} snaps >250 m. Both methods are provisional; inherited 100/250 m flags are review aids, not approved acceptance cutoffs. Multipart share <75%: {int(lc.largest_share_below_75pct.sum())}; LC/centroid displacement >250 m: {int(lc.displacement_over_250m.sum())}.
- LC origins occupy **{lc.network_component.nunique()} components**. **{len(lc_no)} tracts ({len(pos_no)} populated; known population {pos_no.E_TOTPOP.sum():,.0f})** have no passed access proxy in their component even in the property QA superset. The unapproved positive-population/valid-rank comparison cohort contains **{int((common&~lc.has_any_QA_superset_access_in_component).sum())}** such tracts. Do not drop them or fabricate links/costs. A final approved candidate filter may expose further disconnected demand.
- **11 populated missing-rank tracts ({missingpop:,.0f} residents)** remain. Unmatched tract **36085990100** remains with unknown population/rank, not zero.
- **{len(detours)} sample routes have network/straight-distance ratio >3**. The route table distinguishes finite detours from component no-path cases; the supplied network is not repaired. Single-access may also expose a component mismatch when other property proxies are reachable.
- Nearby barrier/entrance evidence is limited to the frozen highway response. Untagged fences, locked gates, grades, access restrictions and true entrances cannot be ruled out. PROVISIONAL_QA_PASS is a computational screen, never official or field-validated entrance status. The 2 m evidence search is conservative and may refer to a nearby separate feature.
- **Graph-wide restriction policy is a material additional matrix blocker:** {private_edges} directed arcs are exactly `foot=private`; {permission_edges} have foot/access restriction review flags. Some general access restrictions may have explicit pedestrian overrides, so these counts are review evidence, not blanket deletion instructions. The ten sample paths use {len(restricted)} flagged edges. Approve restriction/override handling in a documented routing view of the immutable archive and rerun connectivity before matrix construction.
- **{inside_count} sample origins or snapped nodes lie inside the target property.** Their positive costs measure travel to a screened boundary proxy. This does not establish an interior CDP position or justify automatically setting cost to zero. Review origin representativeness and explicitly settle this interpretation before the matrix.
- Frozen parallel reverse edges sometimes have different keys. Reciprocal endpoint-pair length multisets passed tolerance; no topology or costs were altered. Nonnegative self loops are omitted only from the shortest-path diagnostic view, where they cannot improve a path.

## Decisions still needing project approval

1. Category/jurisdiction rules and total-property-acreage threshold defining eligible properties.
2. Accept/reject/defer the 14 proposed repairs; define treatment of properties without accepted access proxies.
3. Source CRS provenance; tract origin rule and validated origin-to-network connector/snapping rules, especially outliers.
4. Property-level proxy acceptance and access aggregation. Approve or revise the diagnostic fixed single-access rule: stronger tagged evidence, larger network component, stable edge/station ordering independent of demand costs.
5. Common comparison cohort and treatment of missing ranks, unmatched tract and disconnected demand/candidates. No silent exclusion or imputation.

## Exactly what remains before the final cost matrix is valid

Freeze the approved property universe and accepted geometry version; verify source CRS; approve and validate origins and their actual pedestrian network access; accept property proxies after topology/tag/map review and settle multi/single-access conventions; approve network restriction/foot-override handling without changing the archive; resolve cohort and every disconnected/no-proxy exception with explicit policies; rerun reachability and route QA against those approved inputs, investigate long snaps/no-paths/detours, and require complete origin/property IDs with finite distances or explicitly permitted unreachable status. Only then build the matrix in meters on the frozen network's approved routing view, with same-edge offsets and a documented connector-cost policy. These sample routes are not that matrix.

The FAIL statuses describe unmet universal geometry/proxy/reachability tests, not a verdict that the entire graph is unusable. PENDING denotes unresolved evidence or project choices. [All observed gates and exception files](data_quality_summary.csv).
'''
(out/'implementation_report_detailed.md').write_text(text,encoding='utf-8')
short=f'''# Provisional spatial QA — October 19, 2026

Approach A and EPSG:32618 are recorded as approved. The frozen graph and all raw/prepared source files were preserved. No candidate filter, geometry repair, final origin or modeling cohort was approved; no final matrix, optimization, commit or push was performed.

## Outputs

- Category-by-borough acreage-only profiles and maps: 1,137 properties >=0.5 acre, 864 >=1 acre, 518 >=2 acres. Category eligibility counts remain unreported.
- Centroid and reused largest-component point-on-surface comparisons for all 2,325 tracts; snap, component and origin exception files.
- Frozen network component sizes and five-borough coverage; {len(cross):,} crossing diagnostic records; {summary['passed_proxy_properties']:,} properties with provisional screened proxies in the all-property QA superset.
- Ten geographically diverse successful sample routes, single-access comparisons and {len(no_path)} explicit no-path examples/controls. Fourteen existing repair-review map sets reused unchanged.
- [Map gallery](map_gallery.html), [PASS/FAIL/PENDING gates](data_quality_summary.csv), [methods](methodology_PROVISIONAL.md), [detailed findings](implementation_report_detailed.md) and independent route audit.

## Major anomalies

Fourteen original property geometries are invalid; {summary['property_superset_without_passed_proxy']:,} properties have no passed proxy. Centroids fall outside 19 tracts. Largest-component points have {int(lc.snap_over_250m.sum())} preliminary snaps >250 m; centroids have {int(cent.snap_over_250m.sum())}. These are review flags, not accepted connector distances.

{len(lc_no)} largest-component origins ({len(pos_no)} populated; {pos_no.E_TOTPOP.sum():,.0f} known residents) have no passed proxy in their component even in the QA superset. All remain recorded. The 11 populated missing-rank tracts ({missingpop:,.0f} people) and unmatched 36085990100 are retained. {len(detours)} sample routes have detour ratio >3. Component count alone is not failure. {inside_count} sample origins or snapped nodes lie within their target property; one snaps outside to a disconnected component, requiring origin/access interpretation review.

The frozen graph also contains **{private_edges} directed arcs tagged foot=private**. None of the ten sample paths uses a flagged restricted edge, but graph-wide permission/foot-override handling remains a material matrix blocker.

## Approval and matrix gates

Approve the category/jurisdiction/acreage filter; accept/reject/defer the 14 repairs; verify CSV source-CRS provenance; approve tract origins and actual pedestrian origin-to-network access; validate property proxies and their aggregation/single-access rule; approve network permission/override handling; settle the common cohort and disconnected/no-proxy policies.

Then rerun reachability, route and outlier QA on that exact approved universe, investigate every material no-path/long-snap/detour case, and require complete ID coverage with finite costs or explicitly authorized unreachable status. Only then construct the walking-cost matrix in meters on the frozen graph. Sample costs exclude unvalidated origin connectors. Screened OSM proxies are never official entrances.
'''
(out/'implementation_report.md').write_text(short,encoding='utf-8')
gallery=['<!doctype html><html><head><meta charset="utf-8"><title>Provisional Approach A QA</title><style>body{font:16px system-ui;margin:30px;max-width:1200px}img{max-width:100%;border:1px solid #ddd}section{margin:35px 0}p{line-height:1.5}</style></head><body><h1>Provisional Approach A spatial QA</h1><p>All-property method tests, not an approved candidate universe. Proxies are not official entrances. No final cost matrix.</p><p><a href="implementation_report.md">Implementation report</a> · <a href="data_quality_summary.csv">PASS / FAIL / PENDING</a></p>']
for file in sorted((out/'maps').rglob('*.png')):
    rel=file.relative_to(out).as_posix();gallery.append(f'<section><h2>{html.escape(file.stem)}</h2><a href="{rel}"><img loading="lazy" src="{rel}" alt="{html.escape(file.stem)}"></a></section>')
gallery.append('</body></html>');(out/'map_gallery.html').write_text('\n'.join(gallery),encoding='utf-8')
versions={'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'geopandas':gpd.__version__,'shapely':shapely.__version__,'networkx':nx.__version__,'pyproj':pyproj.__version__,'scripts':{name:sha(Path(__file__).with_name(name)) for name in ['approach_a_spatial_qa.py','audit_approach_routes.py','finish_approach_a.py']}};(out/'software_provenance.json').write_text(json.dumps(versions,indent=2),encoding='utf-8')
# Contact sheets are inspection aids, not replacements for full-size exported maps.
for group in ['routes','crossings']:
    files=sorted((out/'maps'/group).glob('*.png'))
    for start in range(0,len(files),4):
        canvas=Image.new('RGB',(1600,1400),'white')
        for j,file in enumerate(files[start:start+4]):
            im=Image.open(file).convert('RGB');im.thumbnail((790,675));x=(j%2)*800;y=(j//2)*700;canvas.paste(im,(x,y+20));ImageDraw.Draw(canvas).text((x+5,y+3),file.stem,fill='black')
        contact=out/'inspection_contact_sheets';contact.mkdir(exist_ok=True);canvas.save(contact/f'approach_{group}_{start//4+1}.png')
print(text)
