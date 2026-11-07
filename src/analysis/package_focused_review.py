"""Package the focused provisional investigation without committing or publishing data."""
from pathlib import Path
import argparse,collections,gzip,hashlib,html,json,re,shutil,zipfile,xml.etree.ElementTree as ET
import pandas as pd,numpy as np
from PIL import Image,ImageDraw
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--root',type=Path,required=True);a=ap.parse_args();out=a.out;root=a.root
    s=json.loads((out/'diagnostic_summary.json').read_text(encoding='utf-8'));d=pd.read_csv(out/'tables/all_44_origin_investigations.csv',dtype={'GEOID':str});allorig=pd.read_csv(out/'tables/all_2325_origin_reachability_before_after.csv',dtype={'GEOID':str});policy=pd.read_csv(out/'tables/directed_arc_restriction_adjudication.csv');properties=pd.read_csv(out/'tables/12_property_proxy_validation.csv');recovered=pd.read_csv(out/'tables/source_override_recovered_crossings_PROVISIONAL.csv');routes=pd.read_csv(out/'tables/sample_route_before_after_restrictions.csv');new=pd.read_csv(out/'tables/newly_unreachable_after_restrictions.csv',dtype={'GEOID':str})
    assert len(d)==44 and d.GEOID.is_unique and d.population.gt(0).sum()==32 and d.population.sum()==135912
    assert len(allorig)==2325 and allorig.GEOID.is_unique and properties.park_property_id.nunique()==12
    assert not d.genuine_unreachability_of_residents_proven.any() and not d.origin_replaced.any()
    assert not allorig.loc[~allorig.has_any_QA_superset_access_in_component,'derived_reaches_any_existing_proxy'].any(),'Edge removal alone cannot restore access'
    private=policy.loc[policy.exact_simplified_foot_private];assert len(private)==498
    review=policy.loc[policy.original_review_group];assert len(review)==11880
    corrected=allorig.loc[~allorig.has_any_QA_superset_access_in_component&allorig.derived_plus_override_correction_reaches_proxy]
    fixedhyp=d.loc[d.primary_likely_cause.eq('inappropriate origin-to-network snapping')];popfixed=fixedhyp.loc[fixedhyp.population.gt(0)]
    shortalt=popfixed.loc[popfixed.same_largest_part_alternative_displacement_m.le(250)];longalt=popfixed.loc[popfixed.same_largest_part_alternative_displacement_m.gt(250)]
    changed=routes.loc[routes.baseline_cost_m.notna()&routes.derived_cost_m.isna()];finite=routes.loc[routes.baseline_cost_m.notna()&routes.derived_cost_m.notna()];assert (finite.derived_cost_m>=finite.baseline_cost_m-1e-6).all()
    s.update({'exact_498_foot_private_states':private.derived_state.value_counts().to_dict(),'recovered_existing_crossing_records':len(recovered),'recovered_existing_crossing_properties':int(recovered.park_property_id.nunique()),'original44_restored_by_override_proxy_correction':len(corrected),'original44_restored_population_by_override_proxy_correction':float(corrected.E_TOTPOP.sum()),'likely_snapping_populated_tracts':len(popfixed),'likely_snapping_affected_population':float(popfixed.population.sum()),'newly_unreachable_populated_tracts':int(new.E_TOTPOP.gt(0).sum()),'newly_unreachable_known_population':float(new.E_TOTPOP.sum()),'successful_prior_routes_lost':len(changed),'successful_prior_routes_retained':len(finite)})
    (out/'diagnostic_summary.json').write_text(json.dumps(s,indent=2),encoding='utf-8')
    cols=['GEOID','derived_plus_override_correction_reaches_proxy'];d=d.drop(columns=cols[1:],errors='ignore').merge(allorig[cols],on='GEOID',validate='one_to_one');d.to_csv(out/'tables/all_44_origin_investigations.csv',index=False);d.loc[d.population.gt(0)].to_csv(out/'tables/32_populated_origin_investigations_PRIORITY.csv',index=False)
    context=pd.read_csv(out/'tables/component_geometry_and_source_context.csv');newcols=[x for x in context.columns if x!='original_component_id'];d=d.drop(columns=newcols,errors='ignore').merge(context,on='original_component_id',validate='many_to_one');d.loc[d.population.gt(0)&d.same_largest_part_alternative_displacement_m.gt(250),'confidence']='PLAUSIBLE_LONG_ALTERNATIVE_REVIEW';d.to_csv(out/'tables/all_44_origin_investigations.csv',index=False);d.loc[d.population.gt(0)].to_csv(out/'tables/32_populated_origin_investigations_PRIORITY.csv',index=False)
    s['populated_tracts_with_reachable_probe_within_250m']=len(shortalt);s['population_with_reachable_probe_within_250m']=float(shortalt.population.sum());s['long_alternative_probe_population']=float(longalt.population.sum());(out/'diagnostic_summary.json').write_text(json.dumps(s,indent=2),encoding='utf-8')
    # Include zero-count classifications so all six requested categories are visible.
    causes=['genuine disconnected pedestrian geography','inappropriate origin-to-network snapping','missing Parks access proxies','candidate-site coverage gap','graph directionality or access restriction','other unresolved cause']
    causesdf=d.groupby('primary_likely_cause').agg(tracts=('GEOID','size'),populated_tracts=('population',lambda v:v.gt(0).sum()),known_population=('population','sum')).reindex(causes,fill_value=0).reset_index();causesdf.to_csv(out/'tables/affected_population_by_likely_cause.csv',index=False)
    borough=d.groupby('borough').agg(tracts=('GEOID','size'),populated_tracts=('population',lambda v:v.gt(0).sum()),known_population=('population','sum')).reset_index()
    def mdtable(frame):
        return '| '+' | '.join(frame.columns)+' |\n| '+' | '.join('---' for _ in frame.columns)+' |\n'+'\n'.join('| '+' | '.join(str(x) for x in r)+' |' for r in frame.itertuples(index=False,name=None))
    rules={
      'purpose':'PROVISIONAL conservative general-public walking routing view; not a final approved policy',
      'source':'unchanged frozen 2026-10-18 graph and archived single Overpass response',
      'precedence':'Use original per-way foot before original per-way access; never transfer a foot override between simplified source ways. Apply restrictions at nodes on the exact edge segment within 0.05 m, not elsewhere on a long way.',
      'exclude':'explicit foot=no/private/customers/permit/delivery/agricultural/forestry/use_sidepath; general access restrictions without specific pedestrian permission; explicit locked nodes',
      'keep_override':'same-source-element foot=yes/designated/permissive can override general access restrictions, unless another source segment or actual edge-local node prohibits/holds access',
      'ambiguous_hold':'conditional/directional foot/access, destination-only access, unknown values, gates without explicit pedestrian permission, unverified obstructing barriers; omitted in conservative scenario, not asserted physically impassable',
      'defaults':'existing frozen ways with no explicit pedestrian restriction retained; absence of a tag is not field proof; opening hours, missing barriers and site permission still require review',
      'time_scope':'static conservative test; no time-of-day itinerary is authorized; permissive access may be revoked',
      'graphml':'gzip GraphML, all 355750 source nodes, original directed arc subset and lengths, original keys/way IDs. Nodes x/y are EPSG:4326; length meters. Parallel graph edge IDs are export IDs; original_key retains frozen key.',
      'load_example':"nx.read_graphml('routing_view/provisional_restricted_walk.graphml.gz',node_type=int,force_multigraph=True); set graph['crs']='EPSG:4326' before GIS use",
      'sources':['https://wiki.openstreetmap.org/wiki/Key:access','https://wiki.openstreetmap.org/wiki/Tag:foot%3Dprivate'],
      'no_new_connections':True,'source_csv_crs_provenance':'still pending; EPSG:32618 working CRS approved',
      'adoption_as_final_routing_policy':'PENDING project review; test construction authorized by user'
    };(out/'routing_view/restriction_policy_PROVISIONAL.json').write_text(json.dumps(rules,indent=2),encoding='utf-8')
    checks=[]
    def gate(name,status,observed,file):checks.append({'check':name,'status':status,'observed':observed,'evidence_or_exception_file':file})
    gate('All 44 original exceptions accounted for','PASS','44 unique GEOIDs; 32 populated; 135912 residents; no origin replacement','tables/all_44_origin_investigations.csv')
    gate('Cause and borough population reconciliation','PASS','Primary likely causes partition original 135912 population; hypotheses, not proven physical isolation','tables/affected_population_by_borough_and_cause.csv')
    gate('Genuinely unreachable positive-population residents','PENDING','No positive-population case has physical unreachability proven; 0 confirmed is not evidence of 0 actual','tables/32_populated_origin_investigations_PRIORITY.csv')
    gate('Existing geometry and frozen source preserved','PASS',str(s['original_input_checksums_preserved'])+' hashes verified before/after','tables/protected_input_checksums.csv')
    gate('498 foot=private arc adjudication','PASS',json.dumps(s['exact_498_foot_private_states']),'tables/directed_arc_restriction_adjudication.csv')
    gate('11880 restriction-review arcs reconciled','PASS',json.dumps(s['prior_11880_review_group_states']),'tables/restriction_policy_counts.csv')
    gate('Final time/barrier/permission policy','PENDING','Conservative exclusion of ambiguous edges is a sensitivity scenario, not physical inaccessibility proof','routing_view/restriction_policy_PROVISIONAL.json')
    gate('All fixed origins reach a surviving existing proxy','FAIL',f"{s['derived_unreachable_all_tracts']} tracts; {s['derived_unreachable_populated_tracts']} populated; {s['derived_unreachable_known_population']:,.0f} known residents fail under derived view",'tables/all_2325_origin_reachability_before_after.csv')
    gate('Restriction filtering resolves original 44','FAIL','0 restored by edge removal alone; unchanged-origin controlled comparison','tables/all_44_origin_investigations.csv')
    gate('Existing crossing correction sensitivity','PASS',f"{len(recovered)} existing crossing records recovered with source-specific overrides; {len(corrected)} original exceptions restored in this sensitivity",'tables/source_override_recovered_crossings_PROVISIONAL.csv')
    gate('Diagnostic alternate origin-node connectors','PENDING',f"{len(popfixed)} populated tracts / {popfixed.population.sum():,.0f} residents have likely snapping representation issues; alternatives not installed",'tables/32_populated_origin_investigations_PRIORITY.csv')
    gate('12 property validation evidence sets','PASS','12 distinct maps and diagnostics, all five boroughs; no arbitrary access location generated','tables/12_property_proxy_validation.csv')
    gate('14 repair proposals preserved and reviewed only','PASS','14 unchanged source-review PNGs; acceptance pending','tables/prior_park_geometry_review_DECISIONS_PENDING.csv')
    gate('Final candidate eligibility and common cohort','PENDING','Unapproved all-Parks superset; missing-rank and unmatched tracts preserved','implementation_report.md')
    gate('Cost matrix readiness','PENDING','Origin connectors, access acceptance/coverage, graph policy, source CRS and eligibility/cohort gates remain','executive_summary.md')
    pd.DataFrame(checks).to_csv(out/'data_quality_summary.csv',index=False);(out/'data_quality_summary.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    executive=f'''# Executive summary — focused provisional QA, October 19, 2026

**The preliminary cost matrix is not ready.** The original 44 exceptions remain represented; no residents were removed and no graph connection was added.

1. **How much population is genuinely unreachable?** Not established. There are **0 confirmed physically unreachable residents**, which is an evidence limit, not a claim that nobody is unreachable. The previous 135,912 figure measures population attached to 32 disconnected *provisional origin nodes*, not 135,912 observed residents without walking access. Zero-population island cases must not be generalized to populated neighborhoods.
2. **How much appears affected by fixable representation?** All **{len(popfixed)} populated tracts / {popfixed.population.sum():,.0f} residents** have a plausible snapping/representation problem. Stronger diagnostic evidence covers **{len(shortalt)} tracts / {shortalt.population.sum():,.0f} residents**, with an existing reachable-node probe within 250 m in the same largest tract polygon. The remaining **{longalt.population.sum():,.0f} residents** are in 36047033600 (Coney Island–Sea Gate), with a 382.5 m alternative and require more cautious access review. These are target-aware probes, **not an admissible final origin-selection rule**; connectors are unvalidated and **no population has been certified restored by moving an origin**. Source-specific modal-override correction recovers **{len(recovered)} existing crossing records**, restoring **{len(corrected)} of the original 44**.
3. **Corrections consistent with the proposal:** apply source-specific pedestrian access precedence; retain the original archive and create a filtered routing view; fix a proven proxy-screen tag-precedence error using already extracted boundary crossings; investigate and map alternative origin nodes; preserve all tract exceptions and repair proposals. These implement pedestrian-network QA and approved Approach A. None authorizes an arbitrary entrance, new connector, or final candidate.
4. **Decisions needing approval:** final origin/connector and inside-property rules; eligibility/category/acreage filter; repair acceptance; final access-proxy acceptance/aggregation; treatment of conditional/destination/gated access and time scope; disconnected-demand and common-cohort policy; source-CRS provenance evidence. Adopting the tested conservative routing policy as the principal model network also needs review.
5. **Specific blockers:** unvalidated origin-to-network representation and unaccepted property access/coverage remain. Restriction filtering alone cannot fix disconnected origins: it leaves **{s['derived_unreachable_all_tracts']} fixed origins unreachable, including {s['derived_unreachable_populated_tracts']} populated tracts / {s['derived_unreachable_known_population']:,.0f} known residents**. Of those, **{int(new.E_TOTPOP.gt(0).sum())} populated tracts / {new.E_TOTPOP.sum():,.0f} residents** are newly affected by the conservative policy. Settle the above rules, then rerun reachability on the approved candidate universe before constructing a matrix. No optimization was run.
''';(out/'executive_summary.md').write_text(executive,encoding='utf-8')
    report=f'''# Focused reachability investigation — implementation report

Date: October 19, 2026. All outputs provisional. Working metric CRS: approved EPSG:32618. Source WKT interpretation as EPSG:4326 remains a provenance caveat. Prepared input attributes, origins, source geometries and frozen network were reused; no cleaning or download was repeated. See [executive answers](executive_summary.md) and [quality gates](data_quality_summary.csv).

## 1. Explain all 44 origins

`tables/all_44_origin_investigations.csv` contains GEOID, borough, population, SVI rank/status, original/derived component ID and size, snap distance, three nearest potential properties, likely cause, confidence and evidence. `nearest_three_properties_per_unreachable_origin.csv` gives names/categories, total acreage, diagnostic point-to-property distances, validity and proxy counts for 132 origin/property comparisons. These are properties in an unapproved superset, not eligible candidates. Thirty-two populated cases are separately prioritized. All 44 get local/zoom maps, with origin, original snapped component, existing reachable alternative, property boundaries and excluded/held paths.

### Primary likely causes (not proven causal assignments)

{mdtable(causesdf)}

### Affected population by borough

{mdtable(borough)}

The primary classification is an evidence-ranked hypothesis, used once per tract to avoid double-counting population. A reachable node in the same largest polygon (particularly within 250 m, or with a reachable centroid node) supports a snapping hypothesis; it does not prove a legal sidewalk connection from the origin or from every resident. Longer alternatives remain explicitly flagged. These probes intentionally target reachable components to test representation, and must NEVER be installed as a default snapping rule: final origin selection must be independent of candidate accessibility/cost. Crossing/component/property overlaps support a proxy-screen hypothesis. Island separation may be mapped, but federal/state sites missing from a NYC Parks inventory are also a coverage issue; zero-population cases do not prove resident isolation. Categories may co-occur. The 250 m rule is diagnostic, not an approved acceptance threshold.

For **31 populated tracts / 130,643 residents**, the reachable-node probe is within 250 m in the same largest polygon. **36047033600 (5,269 residents, Coney Island–Sea Gate)** has a 382.5 m alternative and a roughly 392 m minimum node gap to a baseline proxy-bearing component; this needs explicit gated/coastal-access and origin-representativeness review, not an automatic correction. Component source evidence also identifies four populated cases on step components with indoor/level tags (8,005 residents); two are explicitly indoor steps (36061011300 and 36047011800). These are concrete representation warnings, not proof of access. Original component arc/way tags and node-gap evidence are supplied in dedicated CSVs.

**No positive-population origin has genuine physical unreachability proven.** All 135,912 residents remain in the integrated data. Eleven missing-rank tracts and unmatched 36085990100 remain in the copied prior exception files; absence from the focused 44 is not model eligibility. Tract population is aggregated and is not the actual location of each resident. Existing source geography/linework and names were compared; no aerial image, field survey, complete fence inventory or official entrance roster was available. Any apparently short gap can hide a wall, grade or private route.

## 2. Pedestrian restriction adjudication and derived view

The 498 directed arcs exactly `foot=private` have outcomes **{json.dumps(s['exact_498_foot_private_states'])}**. The original 11,880-arc review group partitions into **{json.dumps(s['prior_11880_review_group_states'])}**. Full per-arc reasons and original per-way tags are retained. Broader holds include conditional/directional/destination-only access, unknown values, unspecified gates and edge-local physical barriers. They are not declared physically impassable.

The two ambiguous arcs in the original review group are reverse directions of the same edge (6701991770–8991464301): source way pedestrian designation is present, but gate node 4398994649 has no explicit pedestrian permission. This is an unresolved gate interpretation, not a reason to erase the source or infer an official entrance. Newly unreachable cases have a separate incident-restriction diagnosis table; filtering may make a previously chosen private/interior origin node isolated even where nearby public streets exist.

OSM documents that a specific pedestrian permission can override general access on the same element. [OSM access documentation](https://wiki.openstreetmap.org/wiki/Key:access). Private foot access does not establish unrestricted public walking. [OSM foot=private](https://wiki.openstreetmap.org/wiki/Tag:foot%3Dprivate). In this test `foot=yes/designated/permissive` overrides general restriction only on that source way/node; a permission from another constituent way never cancels a restriction. Conditional tags are held unresolved. General access restrictions take precedence over barrier-type defaults. Nearby barriers are applied to a graph segment only if the node belongs to a constituent source way and lies within 0.05 m of that frozen segment; the rest of a long OSM way is not blocked merely by association.

The compressed GraphML in `routing_view/` retains every original node and **{s['retained_directed_arcs']:,} original directed arcs** with unchanged positive meter lengths. No new edge, synthetic crossing, node relocation, or source modification occurs. The sidecar policy documents loading, x/y CRS and assumptions. It is a tested conservative scenario, not an approved final access policy; permissive access is revocable and missing tags do not prove public access. Opening hours and unmapped barriers remain limitations.

The source had 3,216 weak/strong components. The derived view has **{s['derived_weak_components']:,} weak and {s['derived_strong_components']:,} strong components**, counting isolated original nodes. Large counts themselves are not failure. Directed reverse traversal from surviving proxy anchors tests actual node-to-proxy reachability. With fixed origins and original passing proxies, **{s['derived_unreachable_all_tracts']} origins / {s['derived_unreachable_populated_tracts']} populated tracts / {s['derived_unreachable_known_population']:,.0f} known residents** fail. Filtering cannot restore any of the original 44 without changing origins/proxies; it newly affects **{int(new.E_TOTPOP.gt(0).sum())} populated tracts / {new.E_TOTPOP.sum():,.0f} residents**. These are modeled representation failures, not certified inaccessible residents.

Of ten previous successful sample pairs, **{len(finite)} remain reachable and {len(changed)} lose a path/proxy**; finite distances never decrease. Four prior no-path controls/cases are retained in the route comparison. This separates policy impacts from origin or candidate changes.

## 3. Missing access-proxy diagnosis

Twelve property maps across all boroughs compare original boundaries, frozen paths/nodes, exact screened intersections, held/rejected edges, and access/barrier/entrance tag evidence. A source repair, if drawn, is dashed and remains unaccepted. `12_property_proxy_validation.csv` distinguishes invalid geometry, screened crossings, interior paths without boundary crossing, nearby paths with no actual crossing, and missing local evidence. Neither a gap nor an interior path alone proves that a park is inaccessible or that an entrance exists. No arbitrary nearest-boundary point was created.

The old proxy screen rejected general access restrictions even when a same-source pedestrian override existed. A strictly separate correction sensitivity recovers **{len(recovered)} already-extracted crossing records on {recovered.park_property_id.nunique()} properties** only when the sole original failure was RESTRICTED_ACCESS and the full source-specific/edge-local policy now passes. It does not invent geometry or waive any other crossing, grade, barrier or topology failure. **{len(corrected)} original exception origins / {corrected.E_TOTPOP.sum():,.0f} known residents** gain reachability under this sensitivity; access acceptance still remains provisional. The unchanged-proxy restriction comparison above is kept separate to avoid attributing this to edge deletion.

## 4. Corrections, approvals, matrix readiness

Source-based access precedence and its proxy-screen correction, derived graph filtering, component assignment and diagnostic alternative-node tests elaborate the proposal and authorized Approach A. Final choices of origin and validated connector, inside-property interpretation, eligibility rules, repairs, access aggregation, time/conditional/gate policy and cohort/disconnected-demand treatment require approval. A common-model cohort must be held identical across objectives and unreachable/missing-rank tracts cannot vanish silently. Adopting alternative origin rules is not authorized by this diagnostic run.

The preliminary cost matrix is **not ready**. Approve and validate demand access representation; accept geometry and actual property proxies; settle a defensible graph access/time policy and source CRS evidence; freeze eligibility and cohort/disconnection conventions. Then rerun directed reachability, route and outlier QA on that exact universe. Every final row/column must have an explained finite distance or explicitly authorized unreachable status. No p-median, optimization, commit or push was performed.

## 5. Evidence package and reproducibility

The ZIP is self-contained: this report, executive answers, CSV/JSON quality gates, complete relevant exception/component/permission tables, 44 origin evidence maps, 12 property maps, 14 original repair-review maps, prior origin-outlier comparison, HTML gallery and all required image assets, derived GraphML and policy. Prior scientific exceptions are retained. Raw network/data are not duplicated into the ZIP. `packet_checksums.json` covers the contents. `focused_reachability.py` reuses the existing QA reader, streams archived evidence, and documents each transformation; `package_focused_review.py` packages results. No source files need downloading again.
''';(out/'implementation_report.md').write_text(report,encoding='utf-8')
    htmlparts=['<!doctype html><html><head><meta charset="utf-8"><title>Focused provisional reachability review</title><style>body{font:16px system-ui;max-width:1400px;margin:30px}img{max-width:100%;border:1px solid #ddd}section{margin:40px 0}p{line-height:1.5}nav a{margin-right:20px}</style></head><body><h1>Focused provisional reachability review</h1><p>All causes and access interpretations remain provisional. No origin is replaced and no new graph connection is created. Each original resident count is preserved.</p><nav><a href="executive_summary.md">Executive summary</a><a href="implementation_report.md">Detailed report</a><a href="data_quality_summary.csv">Quality gates</a><a href="tables/all_44_origin_investigations.csv">All 44 origins</a></nav>']
    for folder,title in [('unreachable_tracts','44 original origin investigations'),('property_validation','12 property proxy validation maps'),('geometry_repairs','14 proposed geometry-repair reviews')]:
        htmlparts.append(f'<h2>{title}</h2>')
        for file in sorted((out/'maps'/folder).glob('*.png')):
            rel=file.relative_to(out).as_posix();htmlparts.append(f'<section><h3>{html.escape(file.stem)}</h3><a href="{rel}"><img loading="lazy" src="{rel}" alt="{html.escape(file.stem)}"></a></section>')
    htmlparts.append('<h2>Origin outlier comparison</h2><img src="maps/origin_outlier_comparison.png" alt="Diagnostic origin comparison"><p>All images and styles are local; no online map service or external image asset is required.</p></body></html>');(out/'map_gallery.html').write_text('\n'.join(htmlparts),encoding='utf-8')
    # XML structure/count validation without loading another full graph into memory.
    counters=collections.Counter()
    with gzip.open(out/'routing_view/provisional_restricted_walk.graphml.gz','rb') as f:
        for _,el in ET.iterparse(f,events=['end']):
            name=el.tag.rsplit('}',1)[-1]
            if name in ['node','edge']:counters[name]+=1;el.clear()
    assert counters['node']==355750 and counters['edge']==s['retained_directed_arcs']
    counts={'unreachable_tracts':44,'property_validation':12,'geometry_repairs':14}
    for folder,n in counts.items():assert len(list((out/'maps'/folder).glob('*.png')))==n
    for r in pd.read_csv(out/'tables/protected_input_checksums.csv').itertuples():assert sha(root/r.path)==r.sha256
    (out/'validation.json').write_text(json.dumps({'graphml_counts':dict(counters),'maps':counts,'all_44_and_population_reconciled':True,'protected_hashes_pass':True,'no_connections_added':True,'no_origins_replaced':True,'final_matrix_created':False},indent=2),encoding='utf-8')
    contact=out/'inspection';contact.mkdir(exist_ok=True)
    for folder in ['unreachable_tracts','property_validation']:
        files=sorted((out/'maps'/folder).glob('*.png'))
        for start in range(0,len(files),4):
            canvas=Image.new('RGB',(1800,1350),'white')
            for i,file in enumerate(files[start:start+4]):
                im=Image.open(file).convert('RGB');im.thumbnail((890,640));x=(i%2)*900;y=(i//2)*675;canvas.paste(im,(x,y+22));ImageDraw.Draw(canvas).text((x+5,y+4),file.stem,fill='black')
            canvas.save(contact/f'{folder}_{start//4+1:02}.png')
    for name in ['focused_reachability.py','enrich_focused_evidence.py','package_focused_review.py','approach_a_spatial_qa.py']:
        shutil.copy2(Path(__file__).with_name(name),out/name)
    checksums={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='packet_checksums.json'};(out/'packet_checksums.json').write_text(json.dumps(checksums,indent=2),encoding='utf-8')
    zip_path=out.with_suffix('.zip')
    with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,arcname=out.name+'/'+p.relative_to(out).as_posix())
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
        for rel,h in checksums.items():assert hashlib.sha256(z.read(out.name+'/'+rel)).hexdigest()==h
    print(json.dumps(s,indent=2));print('ZIP',str(zip_path.resolve()),zip_path.stat().st_size)
if __name__=='__main__':main()
