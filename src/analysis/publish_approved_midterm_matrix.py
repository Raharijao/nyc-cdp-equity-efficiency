"""Render and register the completed, QA-passing provisional matrix deliverables."""
from pathlib import Path
import csv, html, json, shutil, zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from approved_midterm_matrix import OUT, REVIEW, BASE, sha, dump

def main():
    meta=json.loads((OUT/'matrix_metadata.json').read_text())
    qa=pd.read_csv(OUT/'data_quality_summary.csv')
    assert qa.status.eq('PASS').all() and meta['status']=='READY FOR PRELIMINARY P-MEDIAN MODELING'
    tr=gpd.read_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='all_tracts_with_cohort_flags')
    ori=gpd.read_file(OUT/'final_midterm_universe_PROVISIONAL.gpkg',layer='modeled_origins')
    parks=gpd.read_file(BASE/'midterm_spatial_inputs_PROVISIONAL.gpkg',layer='all_property_analysis_geometry')
    cand=parks.loc[parks.preliminary_candidate_routable]
    no=parks.loc[parks.attribute_eligible&~parks.preliminary_candidate_routable]
    changed=pd.read_csv(OUT/'tables/eight_approved_origin_corrections.csv',dtype={'GEOID':str})
    four=pd.read_csv(OUT/'tables/four_midterm_temporary_exclusions.csv',dtype={'GEOID':str})
    counts=pd.read_csv(OUT/'tables/population_accounting_by_reason_borough.csv')
    distance=pd.read_csv(OUT/'tables/tract_distance_diagnostics.csv',dtype={'GEOID':str})
    colors={'Bronx':'#5b51a3','Brooklyn':'#2d718e','Manhattan':'#b66b27','Queens':'#488861','Staten Island':'#99718e'}
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':16,'figure.facecolor':'white'})
    def finish(fig,axes,title,subtitle,name):
        fig.suptitle(title,fontsize=19,fontweight='bold',x=.06,ha='left',y=.98)
        fig.text(.06,.935,subtitle,fontsize=10,color='#454a50',va='top')
        for ax in np.atleast_1d(axes):
            ax.set_aspect('equal');ax.set_axis_off()
        fig.text(.06,.025,'PROVISIONAL MIDTERM • EPSG:32618 • frozen OSM 2026-10-18 • Parks crossings are research proxies, not official entrances',fontsize=8,color='#454a50')
        fig.savefig(OUT/'maps'/name,dpi=180,bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,11));tr.plot(ax=ax,color='#f2f3f3',edgecolor='#d9dce0',linewidth=.2)
    for b,c in colors.items():ori.loc[ori.borough.eq(b)].plot(ax=ax,color=c,markersize=6,label=b)
    held=tr.loc[tr.midterm_temporary_exclusion];held.plot(ax=ax,color='#f2c8c5',edgecolor='#a5292f',linewidth=1)
    for r in held.itertuples():
        pt=r.geometry.representative_point();ax.annotate(f'{r.GEOID}\n{int(r.E_TOTPOP):,} residents',(pt.x,pt.y),xytext=(9,7),textcoords='offset points',fontsize=7,color='#8b2027',bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':2})
    ax.legend(loc='lower right',frameon=False,title='Approved demand origins')
    finish(fig,ax,'Final preliminary demand cohort','2,226 tracts • 8,594,727 residents\nRed outlines: four temporary holds / 11,576 residents; retained in master data.', 'final_demand_cohort.png')
    fig,ax=plt.subplots(figsize=(11,11));tr.plot(ax=ax,color='#f5f5f3',edgecolor='#e0e2e0',linewidth=.15)
    no.plot(ax=ax,color='#dfb59e',edgecolor='#b36c43',linewidth=.4)
    cand.plot(ax=ax,color='#3d836f',edgecolor='#245647',linewidth=.4)
    # Points make sub-acre-scale shapes visible at city extent; positions are
    # cartographic labels only, never routing access locations.
    cand.geometry.representative_point().plot(ax=ax,color='#245647',markersize=7)
    ax.legend(handles=[Line2D([0],[0],marker='o',color='none',markerfacecolor='#245647',label='431 routable properties'),Line2D([0],[0],marker='s',color='none',markerfacecolor='#dfb59e',label='198 eligible properties without proxies')],loc='lower right',frameon=False)
    finish(fig,ax,'Final preliminary candidate universe','629 attribute-eligible properties (total property ACRES ≥ 1)\n431 with validated crossing proxies; point symbols locate properties, not entrances.', 'final_candidate_universe.png')
    fig,ax=plt.subplots(figsize=(11,11));md=tr.merge(distance[['GEOID','nearest_candidate_m']],on='GEOID',how='left')
    md.plot(ax=ax,column='nearest_candidate_m',cmap='viridis',legend=True,legend_kwds={'label':'Nearest candidate network distance (m)','shrink':.6},missing_kwds={'color':'#ececec'},edgecolor='white',linewidth=.1)
    finish(fig,ax,'Walking distance to the nearest candidate','Only the approved common cohort is colored; gray tracts are excluded.\nDistances start at approved network nodes; no off-network origin connector is included.', 'nearest_candidate_distance.png')
    # Make the accepted eight changes reviewable without recomputing origins.
    attempts=pd.read_csv(REVIEW/'tables/origin_attempted_nodes.csv',dtype={'GEOID':str})
    oq=pd.read_csv(OUT/'tables/origin_geometry_and_component_QA.csv',dtype={'GEOID':str}).set_index('GEOID')
    fig,axs=plt.subplots(4,2,figsize=(12,17))
    for ax,r in zip(axs.flat,changed.itertuples()):
        geom=tr.loc[tr.GEOID.eq(r.GEOID)];geom.plot(ax=ax,color='#e3eef0',edgecolor='#54818c',linewidth=1)
        old=attempts.loc[attempts.GEOID.eq(r.GEOID)&attempts.node.eq(r.baseline_origin_node)].iloc[0];new=oq.loc[r.GEOID]
        ax.scatter(old.node_x_32618,old.node_y_32618,c='#b53b40',marker='x',s=55,label='Baseline node')
        ax.scatter(new.node_x_32618,new.node_y_32618,c='#26745b',s=40,label='Approved node')
        ax.scatter(new.conceptual_x_32618,new.conceptual_y_32618,c='#d49a21',marker='*',s=70,label='Point-on-surface')
        ax.annotate('',xy=(new.node_x_32618,new.node_y_32618),xytext=(old.node_x_32618,old.node_y_32618),arrowprops={'arrowstyle':'->','color':'#70777a','lw':1})
        ax.set_title(f'{r.GEOID} · {r.borough}\n{int(r.E_TOTPOP):,} residents · new displacement {r.pos_to_origin_m:.1f} m',fontsize=10,loc='left')
        ax.set_aspect('equal');ax.set_axis_off()
    axs.flat[0].legend(loc='lower left',fontsize=7,frameon=False)
    fig.suptitle('Eight approved origin corrections',fontsize=20,x=.06,ha='left',y=.995)
    fig.text(.06,.966,'Arrows show assignment changes only; they are not network edges or cost connectors.',fontsize=10)
    fig.subplots_adjust(top=.93,hspace=.28)
    fig.text(.06,.025,'PROVISIONAL MIDTERM • exact reviewed alternatives • all within the same largest tract polygon and 250 m of point-on-surface',fontsize=9)
    fig.savefig(OUT/'maps/eight_approved_origin_corrections.png',dpi=160,bbox_inches='tight');plt.close(fig)

    reasonrows=[]
    for reason,g in counts.groupby('model_exclusion_reason'):
        if reason=='INCLUDED':continue
        unknown=int(g.unknown_population_records.sum());pop=int(g.known_population.sum())
        reasonrows.append(f'| {reason} | {int(g.tracts.sum())} | '+('Unknown (no imputation)' if unknown else f'{pop:,}')+' |')
    fourrows=[f'| {r.GEOID} | {r.borough} | {int(r.E_TOTPOP):,} | {r.RPL_THEMES:.4f} | {r.model_exclusion_reason} |' for r in four.itertuples()]
    fstats=meta['finite_pair_distances_m'];nstats=meta['nearest_candidate_distances_m']
    report=f'''# Provisional midterm walking-distance matrix

**READY FOR PRELIMINARY P-MEDIAN MODELING** — October 25, 2026. Optimization has not been run.

The project lead approved eight exact reviewed origin assignments (37,964 residents) and four temporary exclusions (11,576 residents). The assignments are now implemented in a new derived master and matrix universe. All 2,325 master tract records, original snaps, and accepted-baseline assignments remain available. The four held cases are methodological limitations, not claims of physical inaccessibility, and will be revisited for the final analysis.

## Exact common universe

| Measure | Result |
|---|---:|
| Modeled tracts | 2,226 |
| Modeled population (E_TOTPOP) | 8,594,727 |
| Attribute-eligible Parks properties | 629 |
| Routable candidate GISPROPNUM values | 431 |
| Validated boundary-crossing proxies | 4,224 |
| Eligible properties excluded for no validated proxy | 198 |
| Matrix dimensions | 2,226 × 431 |
| Total cells | {meta['total_cells']:,} |
| Finite cells | {meta['finite_cells']:,} |
| Nonfinite cells | {meta['nonfinite_cells']:,} |
| Included tracts with no finite candidate distance | 0 |
| Candidates with no finite distance from modeled demand | {meta['candidates_without_modeled_demand']} |

Model A and Model B must use this same matrix and its exact row and column keys. Only approved weighting objectives may differ. Missing-rank records are excluded from both. No weighting formula or facility-count scenario is chosen by this delivery.

## Population and exclusions

Known population reconciles: **8,622,467 = 8,594,727 modeled + 27,740 excluded**. There are 99 excluded rows: 98 with known population and one unmatched row whose population is unknown, not imputed as zero. The detailed mutually exclusive accounting is in `tables/population_accounting_by_reason_borough.csv`; individual rows and all overlapping flags remain in the audit/master.

| Primary exclusion reason | Tracts | Known residents |
|---|---:|---:|
{chr(10).join(reasonrows)}

The four newly approved midterm holds are:

| GEOID | Borough | Population | RPL_THEMES (NY state percentile) | Exact temporary exclusion reason |
|---|---|---:|---:|---|
{chr(10).join(fourrows)}

Rosedale's nearest acceptable in-polygon node is 449.2 m from point-on-surface; Fort Hamilton's is 384.7 m and explicit private restrictions remain enforced; Staten Island tract 36085029102 needs 337.9 m. All exceed the approved 250 m envelope. Douglaston-Little Neck remains on a local path component without a screened validated candidate crossing; no golf-course category or invented entrance was approved. Sea Gate's separate 5,269-resident hold remains unchanged.

## Routing and validation

Costs are meters of shortest directed pedestrian-network edge length, minimized over **all** validated crossings for each property. An interior-edge crossing is represented by its permitted approach endpoint plus its exact source-edge offset, proportional to position on the projected geometry and scaled to the frozen edge's length. Shared-node crossings use zero offset. Parallel arcs are reduced to their minimum retained length solely for shortest-path computation. No synthetic edges, private shortcuts, nearest-boundary entrances, or candidate-aware origin search were introduced.

The matrix starts at each approved network node. Point-on-surface displacement is audited separately and is **not** added as an assumed walkable connector. The preserved primary routing view has {meta['network_nodes']:,} nodes and {meta['primary_directed_arcs']:,} directed arcs. Every retained arc and length was compared to the frozen source plus approved restriction adjudication. All 498 foot=private arcs and all EXCLUDE/AMBIGUOUS_HOLD arcs remain absent. Existing approved same-source pedestrian overrides remain allowed. GraphML/GPKG coordinate differences were only floating-point serialization (maximum 2.84e-14 degrees), without coordinate edits.

All included origins have one non-null approved node, within the largest tract polygon and <=250 m from point-on-surface, and a directed route to at least one candidate. All 431 candidates retain valid approved geometry and passed boundary crossings. Origin changes equal the eight reviewed IDs exactly. Independent **forward** NetworkX Dijkstra validated {meta['independent_validation_origin_count']} origin rows (including all eight corrections and all five boroughs) against all 431 columns computed by reverse multi-source Dijkstra, including finite masks and source-edge offsets. Maximum allowed arithmetic discrepancy was 1e-6 m; actual results are in the validation table. NPZ round-trip and exact string keys passed.

The active tract/Parks CSV CRS remains resolved: EPSG:4326 longitude/latitude export -> EPSG:32618 working meters, supported by official metadata and 20 exact coordinate samples. Missing historical download receipts limit retrospective full-file identification, not this CRS interpretation. The unused service-area CSV is not a matrix input.

All protected raw and frozen inputs, accepted integration files, and prior exception-review evidence passed before/after SHA-256 verification. Original sources and previous outputs were not overwritten. No commit or push was performed.

## Nonfinite pairs and distance scale

Every nonfinite pair is explained by disjoint weak network components. They remain **positive infinity**, not zero and not a fabricated large penalty. There are no unexplained within-component failures. A finite cost to every candidate is not an approved requirement; a finite route to at least one candidate is. Subsequent optimization must prohibit infinite-cost assignments and choose facilities that permit coverage in each required network service region. A chosen p can be infeasible even though this input matrix passes QA.

| Walking distance statistic (m) | All finite tract-property pairs | Each tract's nearest candidate |
|---|---:|---:|
| Minimum | {fstats['min']:,.2f} | {nstats['min']:,.2f} |
| Median | {fstats['median']:,.2f} | {nstats['median']:,.2f} |
| Mean | {fstats['mean']:,.2f} | {nstats['mean']:,.2f} |
| 90th percentile | {fstats['p90']:,.2f} | {nstats['p90']:,.2f} |
| 95th percentile | {fstats['p95']:,.2f} | {nstats['p95']:,.2f} |
| 99th percentile | {fstats['p99']:,.2f} | {nstats['p99']:,.2f} |
| Maximum | {fstats['max']:,.2f} | {nstats['max']:,.2f} |

Population-weighted mean distance to the nearest candidate: {meta['population_weighted_mean_nearest_m']:,.2f} m. Long pairwise distances can be valid cross-city routes rather than usable local accessibility. Maximum finite pair: {meta['maximum_finite_pair']['GEOID']} -> {meta['maximum_finite_pair']['GISPROPNUM']}. Row-level nearest and finite-choice counts and column-level accessible population are saved separately.

## Files and use

- `preliminary_walking_distance_m.npz`: float64 `distance_m`, string `GEOID`, string `GISPROPNUM`; load with NumPy `allow_pickle=False`. Positive infinity denotes no directed route.
- `tables/tract_index.csv` and `tables/candidate_property_index.csv`: zero-based matrix keys, cohort fields, population/SVI and property attributes.
- `integrated_master_with_midterm_flags.csv.gz`: all original integrated columns and all 2,325 retained rows with appended origin/cohort audit.
- `final_midterm_universe_PROVISIONAL.gpkg`: all tracts and flags, included origins, routable property geometries and validated proxies, EPSG:32618.
- `approved_configuration.json`, `matrix_metadata.json`, `data_quality_summary.csv`, `pre_matrix_quality_summary.csv`, `checksums.json`, and input checksum tables.
- `tables/eight_approved_origin_corrections.csv`, `four_midterm_temporary_exclusions.csv`, all exclusions/accounting, component and nonfinite block tables, candidate-access exceptions and independent routing validation.
- `maps/` and `map_gallery.html`: final demand, candidate universe, nearest-candidate distances, and the eight approved changes.

The configuration references the exact checksummed primary graph and original frozen graph in their existing locations. The delivery does not duplicate or replace those sources.

## Remaining midterm limitations

The 4 temporary holds and Sea Gate require final-project reconsideration; missing SVI ranks limit the common comparison. The 198 eligible no-proxy properties remain outside the routable candidate universe. Crossings are computationally validated OSM boundary proxies, not official or field-verified entrances. Conditional/destination/customer access and unlocked gates retained under the primary policy remain sensitivity flags. Total property acreage is not usable CDP area, and researcher-constructed candidate properties are not official NYCEM sites. Network-disconnected pairs and property-level minimum access costs remain explicit modeling conventions. Readiness authorizes preliminary modeling inputs, not final siting or an equity-optimal claim.
'''
    (OUT/'implementation_report.md').write_text(report,encoding='utf-8')
    imgs=[('final_demand_cohort.png','Approved demand and four temporary holds'),('final_candidate_universe.png','Routable and no-proxy property universes'),('nearest_candidate_distance.png','Nearest candidate network distance'),('eight_approved_origin_corrections.png','The eight approved origin assignments')]
    gallery='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Provisional midterm matrix map gallery</title><style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:0 20px;background:#f3f5f4;color:#20302c}section{background:white;padding:20px;margin:24px 0;border-radius:10px}img{width:100%;height:auto}h1{font-size:30px}</style><h1>Provisional midterm matrix</h1><p>READY FOR PRELIMINARY P-MEDIAN MODELING · 2,226 tracts · 8,594,727 residents · 431 candidate properties</p><p>OSM crossings are research proxies. Four temporary tract exclusions do not establish physical inaccessibility. All maps use EPSG:32618.</p>'
    for file,title in imgs:gallery+=f'<section><h2>{html.escape(title)}</h2><img src="maps/{file}" alt="{html.escape(title)}"></section>'
    (OUT/'map_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    # Capture exactly the implementation used without placing any large source data in Git.
    for name in ['approved_midterm_matrix.py','publish_approved_midterm_matrix.py']:
        shutil.copy2(Path('src/analysis')/name,OUT/'evidence'/name)
    hashes={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='checksums.json'}
    dump(OUT/'checksums.json',hashes)
    archive=OUT.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(OUT.parent).as_posix())
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    dump(OUT.with_name(OUT.name+'_delivery_checksums.json'),{'zip':archive.as_posix(),'sha256':sha(archive),'bytes':archive.stat().st_size,'matrix_sha256':meta['matrix_sha256']})
    artifact=Path('docs/current_artifacts.json');a=json.loads(artifact.read_text())
    a['routing_readiness']='Exact approved midterm origin/candidate/cohort universe passes directed reachability and matrix QA'
    a['modeling_readiness']='READY FOR PRELIMINARY P-MEDIAN MODELING'
    a['approved_midterm_matrix_2026_10_25']={'directory':OUT.as_posix(),'matrix':(OUT/'preliminary_walking_distance_m.npz').as_posix(),'report':(OUT/'implementation_report.md').as_posix(),'status':meta['status'],'matrix_created':True,'optimization_run':False,'modeled_tracts':2226,'modeled_population':8594727,'candidate_properties':431,'temporary_four_excluded_population':11576,'sha256':meta['matrix_sha256']}
    dump(artifact,a)
    manifest=Path('docs/data_manifest.csv')
    with manifest.open(newline='',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f));fields=list(rows[0])
    paths=['preliminary_walking_distance_m.npz','integrated_master_with_midterm_flags.csv.gz','final_midterm_universe_PROVISIONAL.gpkg','tables/tract_index.csv','tables/candidate_property_index.csv','approved_configuration.json']
    with manifest.open('a',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        for name in paths:
            p=OUT/name
            if any(r['repository_path']==p.as_posix() for r in rows):continue
            writer.writerow({'category':'approved_midterm_matrix','repository_path':p.as_posix(),'original_path':'','bytes':p.stat().st_size,'sha256':sha(p),'intake_date':'2026-10-25','source_reference':f'{BASE.as_posix()}; {REVIEW.as_posix()}; project-lead approval 2026-10-25','status':'PROVISIONAL_MIDTERM_DERIVED_QA_PASS','notes':'Exact 8 approved corrections and 4 temporary holds; original/raw/frozen inputs unchanged; no optimization. See approved_configuration.json.'})
    with Path('docs/decision_log.md').open('a',encoding='utf-8') as f:
        f.write(f'\n\n### Approved midterm matrix validation result\n\nFinal QA passed: 2,226 modeled tracts / 8,594,727 residents, 431 candidate properties and 4,224 validated crossing proxies. The {meta["total_cells"]:,}-cell directed meter matrix contains {meta["finite_cells"]:,} finite and {meta["nonfinite_cells"]:,} explicit +infinity cells, all explained by disjoint components; every included tract reaches at least one candidate. No included origin is unresolved. Model A/B use identical row, candidate and distance keys. All protected inputs and accepted prior evidence remained unchanged. READY FOR PRELIMINARY P-MEDIAN MODELING, not final analysis; p-median was not run. Report: {OUT.as_posix()}/implementation_report.md. Matrix SHA-256: {meta["matrix_sha256"]}.\n')
    print('Published',archive,'bytes',archive.stat().st_size,'files',len(hashes)+1,flush=True)

if __name__=='__main__':main()
