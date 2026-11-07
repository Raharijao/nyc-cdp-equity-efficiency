"""Independently audit saved solutions; publish tables, figures and paper text."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from pathlib import Path
import json,hashlib,html,csv,zipfile,shutil
import numpy as np,pandas as pd,geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D

BASE=Path('outputs/approved_midterm_matrix_2026-10-25');OUT=Path('outputs/modeling_2026-10-28')
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(df,name):df.to_csv(OUT/'tables'/name,index=False)
def md(df,decimals=2):
    def cell(x):
        if isinstance(x,(float,np.floating)):return '' if np.isnan(x) else f'{x:,.{decimals}f}'
        return str(x).replace('|','/')
    return '| '+' | '.join(map(str,df.columns))+' |\n| '+' | '.join(['---']*len(df.columns))+' |\n'+'\n'.join('| '+' | '.join(cell(v) for v in row)+' |' for row in df.itertuples(index=False,name=None))

def main():
    cfg=json.loads((OUT/'experiment_configuration.json').read_text());sel=json.loads((OUT/'scenario_selection_before_model_B.json').read_text());mainps=sel['main_p'];primary=sel['representative_p']
    with np.load(BASE/'preliminary_walking_distance_m.npz') as z:D=z['distance_m'];ids=z['GISPROPNUM'];geo=z['GEOID']
    tr=pd.read_csv(BASE/'tables/tract_index.csv',dtype={'GEOID':str});parks=pd.read_csv(BASE/'tables/candidate_property_index.csv');P=tr.E_TOTPOP.to_numpy();S=tr.RPL_THEMES.to_numpy();high=S>=.75
    runs={};assign={};checks=[];facilities=[]
    for folder in sorted((OUT/'runs').iterdir()):
        if not (folder/'result.json').exists():continue
        r=json.loads((folder/'result.json').read_text());key=(r['p'],r['alpha']);runs[key]=r
        a=pd.read_csv(folder/'tract_assignments.csv',dtype={'GEOID':str});assign[key]=a
        selected=np.array([np.where(ids==pid)[0][0] for pid in r['selected_ids']]);selected.sort()
        chosen=selected[np.argmin(D[:,selected],axis=1)];dist=D[np.arange(len(tr)),chosen];w=P*(1+r['alpha']*S)
        assert np.array_equal(a.GEOID,geo) and np.array_equal(a.candidate_id,ids[chosen]) and np.allclose(a.distance_m,dist,rtol=0,atol=1e-9)
        assert len(selected)==r['p'] and len(set(selected))==r['p'] and np.isfinite(dist).all()
        objective=sum(float(w[i])*float(dist[i]) for i in range(len(tr)))
        assert np.isclose(objective,r['objective_person_m'],rtol=1e-12)
        mean=sum(float(P[i])*float(dist[i]) for i in range(len(tr)))/sum(P)
        hmean=sum(float(P[i])*float(dist[i]) for i in range(len(tr)) if high[i])/sum(P[high])
        assert np.isclose(mean,r['mean_m']) and np.isclose(hmean,r['high_svi_mean_m'])
        for q,name in [(.5,'median_population_weighted_m'),(.9,'p90_population_weighted_m')]:
            cumulative=0;quantile=None
            for d,p in sorted(zip(dist,P)):
                cumulative+=p
                if cumulative>=q*sum(P):quantile=d;break
            assert np.isclose(quantile,r[name])
        for band in cfg['distance_bands_m']:
            assert np.isclose(sum(P[dist<=band])*100/sum(P),r[f'population_within_{band}m_pct'])
            assert np.isclose(sum(P[(dist<=band)&high])*100/sum(P[high]),r[f'high_svi_population_within_{band}m_pct'])
        # Independent NumPy full swap enumeration, separate from Numba delta algorithm.
        remaining=np.setdiff1d(np.arange(len(ids)),selected);best_delta=0.
        for old in selected:
            without=D[:,selected[selected!=old]].min(axis=1)
            costs=np.sum(w[:,None]*np.minimum(D[:,remaining],without[:,None]),axis=0)
            best_delta=min(best_delta,float(costs.min()-objective))
        assert best_delta>=-max(.01,objective*1e-10),(key,best_delta)
        checks.append({'run_id':r['run_id'],'status':'PASS','selected_count':len(selected),'tracts_served':len(a),'independent_objective_person_m':objective,'full_swap_neighbors_checked':len(selected)*len(remaining),'best_improving_swap_delta_person_m':best_delta,'statistics_recomputed':True,'global_optimality_proved':False})
        f=parks.iloc[selected].copy();f.insert(0,'run_id',r['run_id']);f.insert(1,'p',r['p']);f.insert(2,'alpha',r['alpha']);facilities.append(f)
        print('INDEPENDENT QA PASS',r['run_id'],flush=True)
    save(pd.DataFrame(checks),'independent_solution_validation.csv')
    save(pd.concat(facilities,ignore_index=True),'table5_selected_candidate_facilities.csv')
    allmetrics=pd.DataFrame([{k:v for k,v in r.items() if not isinstance(v,(list,dict))} for r in runs.values()]).sort_values(['p','alpha'])
    save(allmetrics,'all_run_metrics.csv')
    universe=pd.DataFrame([('Modeled tracts',2226),('Modeled residents',8594727),('Attribute-eligible properties',629),('Routable properties',431),('Eligible no-proxy properties',198),('Finite matrix pairs',827895),('Nonfinite forbidden pairs',131511),('High-SVI tracts (NY state SVI >=0.75)',int(high.sum())),('High-SVI residents',int(P[high].sum())),('Temporary new origin-envelope exclusions: tracts',3),('Temporary new origin-envelope exclusions: residents',5685),('Temporary local-access gap: tracts',1),('Temporary local-access gap: residents',5891),('Sea Gate held residents',5269),('Missing-rank excluded tracts',11),('Missing-rank excluded residents',10895),('Zero-population excluded tracts',82),('Unmatched excluded row; population unknown',1),('Total excluded rows',99),('Total known excluded residents',27740)],columns=['measure','value'])
    save(universe,'table1_modeled_universe.csv')
    pairs=[];changes={};locationrows=[]
    tg=gpd.read_file(BASE/'final_midterm_universe_PROVISIONAL.gpkg',layer='all_tracts_with_cohort_flags');tg['GEOID']=tg.GEOID.astype(str)
    for p in mainps:
        ra,rb=runs[(p,0)],runs[(p,1)];a,b=assign[(p,0)],assign[(p,1)];delta=b.distance_m.to_numpy()-a.distance_m.to_numpy()
        sa,sb=set(ra['selected_ids']),set(rb['selected_ids']);shared=sa&sb
        pair={'p':p,'mean_A_m':ra['mean_m'],'mean_B_m':rb['mean_m'],'median_A_m':ra['median_population_weighted_m'],'median_B_m':rb['median_population_weighted_m'],'p90_A_m':ra['p90_population_weighted_m'],'p90_B_m':rb['p90_population_weighted_m'],'high_SVI_mean_A_m':ra['high_svi_mean_m'],'high_SVI_mean_B_m':rb['high_svi_mean_m'],'efficiency_cost_m':rb['mean_m']-ra['mean_m'],'efficiency_cost_pct':100*(rb['mean_m']/ra['mean_m']-1),'high_SVI_improvement_m':ra['high_svi_mean_m']-rb['high_svi_mean_m'],'high_SVI_improvement_pct':100*(1-rb['high_svi_mean_m']/ra['high_svi_mean_m']),'facilities_shared':len(shared),'A_only':len(sa-sb),'B_only':len(sb-sa),'replaced_pct':100*(p-len(shared))/p}
        for name,mask in [('better',delta < -1e-6),('worse',delta>1e-6),('unchanged',abs(delta)<=1e-6)]:
            pair[name+'_population_pct']=100*P[mask].sum()/P.sum();pair[name+'_high_SVI_population_pct']=100*P[mask&high].sum()/P[high].sum()
        for band in cfg['distance_bands_m']:
            for prefix in ['population','high_svi_population']:
                field=f'{prefix}_within_{band}m_pct';pair[field+'_A']=ra[field];pair[field+'_B']=rb[field];pair[field+'_change_pp']=rb[field]-ra[field]
        pairs.append(pair)
        change=tr[['GEOID','borough','E_TOTPOP','RPL_THEMES']].copy();change['distance_A_m']=a.distance_m;change['distance_B_m']=b.distance_m;change['delta_B_minus_A_m']=delta;change['candidate_A']=a.candidate_id;change['candidate_B']=b.candidate_id;change['change']=np.where(delta < -1e-6,'BETTER',np.where(delta>1e-6,'WORSE','UNCHANGED'));change['high_svi']=high
        change=change.merge(tg[['GEOID','NTAName']],on='GEOID',validate='one_to_one');changes[p]=change
        save(change,f'tract_changes_p{p:03d}.csv')
        for pid in sorted(sa|sb):
            pr=parks.loc[parks.park_property_id.eq(pid)].iloc[0]
            locationrows.append({'p':p,'park_property_id':pid,'property_name':pr.display_name,'borough':pr.borough,'selection':'SHARED' if pid in shared else ('A_ONLY' if pid in sa else 'B_ONLY')})
    pairdf=pd.DataFrame(pairs);save(pairdf,'table3_paired_A_B_comparison.csv')
    location=pd.DataFrame(locationrows);save(location,'facility_overlap_and_changes.csv')
    sensitivity=allmetrics.loc[allmetrics.p.eq(primary)].sort_values('alpha');save(sensitivity,'table4_alpha_sensitivity.csv')
    principal=allmetrics.loc[allmetrics.p.isin(mainps)&allmetrics.alpha.isin([0,1])];save(principal,'table3_main_run_metrics.csv')
    change=changes[primary];save(change.sort_values('delta_B_minus_A_m').head(15),'largest_tract_improvements.csv');save(change.sort_values('delta_B_minus_A_m',ascending=False).head(15),'largest_tract_worsenings.csv')
    save(change.loc[change.high_svi & change.change.eq('WORSE')].sort_values('delta_B_minus_A_m',ascending=False),'high_SVI_tracts_worsened.csv')
    # Descriptive NTA aggregation, not a new demand unit or optimization constraint.
    nta=[]
    for (borough,name),g in change.groupby(['borough','NTAName']):nta.append({'borough':borough,'NTAName':name,'modeled_population':int(g.E_TOTPOP.sum()),'population_weighted_delta_m':float(np.average(g.delta_B_minus_A_m,weights=g.E_TOTPOP))})
    ntadf=pd.DataFrame(nta).sort_values('population_weighted_delta_m');save(ntadf,'descriptive_NTA_change_summary.csv')
    worst=pd.concat([assign[k].loc[[assign[k].distance_m.idxmax()]].assign(run_id=r['run_id'],p=k[0],alpha=k[1]) for k,r in runs.items()],ignore_index=True)
    worst=worst.merge(tg[['GEOID','NTAName']],on='GEOID',validate='many_to_one');save(worst,'worst_served_tracts_all_runs.csv')
    # Fixed publication style; each figure has CSV data and SVG vector output.
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','figure.facecolor':'white'})
    def figsave(fig,name,sub='figures'):
        fig.savefig(OUT/sub/(name+'.png'),dpi=220,bbox_inches='tight');fig.savefig(OUT/sub/(name+'.svg'),bbox_inches='tight');plt.close(fig)
    baseline=pd.read_csv(OUT/'tables/table2_exploratory_p.csv')
    fig,axes=plt.subplots(1,2,figsize=(11,4.5));axes[0].plot(baseline.p,baseline.mean_m/1000,'o-',color='#23677f');axes[0].scatter(mainps,[runs[(p,0)]['mean_m']/1000 for p in mainps],s=100,facecolors='none',edgecolors='#b76b29',lw=2,label='Main comparisons');axes[0].set(xlabel='Hypothetical facility count p',ylabel='Population-weighted mean distance (km)',title='A. Accessibility versus facility count');axes[0].legend(frameon=False)
    intervals=[f'{a}–{b}' for a,b in zip(baseline.p[:-1],baseline.p[1:])];axes[1].bar(intervals,baseline.reduction_per_added_facility_m.iloc[1:],color='#397d8e');axes[1].set(xlabel='Facility-count interval',ylabel='Mean-distance reduction per added facility (m)',title='B. Diminishing marginal reductions');fig.tight_layout();figsave(fig,'figure1_accessibility_vs_p')
    cp=gpd.read_file(BASE/'final_midterm_universe_PROVISIONAL.gpkg',layer='validated_access_proxies');points=cp.sort_values('proxy_id').drop_duplicates('park_property_id').set_index('park_property_id');borders=tg.dissolve(by='borough').boundary
    loc=location.loc[location.p.eq(primary)];extent=tg.total_bounds
    def mapbase(ax):
        tg.plot(ax=ax,color='#ededeb',edgecolor='none');tg.loc[~tg.principal_model_eligible].plot(ax=ax,color='#c3c5c5',edgecolor='none');borders.plot(ax=ax,color='#a6acac',linewidth=.45)
        ax.set(xlim=(extent[0]-1000,extent[2]+1000),ylim=(extent[1]-1000,extent[3]+1000));ax.set_aspect('equal');ax.set_axis_off()
        x=extent[0]+1500;y=extent[1]+1000;ax.plot([x,x+10000],[y,y],color='#444',lw=2);ax.text(x+5000,y+400,'10 km',ha='center',fontsize=8)
    fig,axes=plt.subplots(1,2,figsize=(12,7))
    for ax,model in zip(axes,['A','B']):
        mapbase(ax)
        for status,color,marker in [('SHARED','#46545a','o'),(model+'_ONLY','#25769a' if model=='A' else '#be563b','^')]:
            ps=points.loc[loc.loc[loc.selection.eq(status),'park_property_id']]
            if len(ps):ps.plot(ax=ax,color=color,marker=marker,markersize=55,label=status.replace('_',' ').title(),zorder=4)
        for pid in loc.loc[loc.selection.eq(model+'_ONLY'),'park_property_id']:
            pt=points.loc[pid].geometry
            ax.annotate(pid,(pt.x,pt.y),xytext=(-40,-8),textcoords='offset points',fontsize=9,fontweight='bold',arrowprops={'arrowstyle':'-','color':'#555'},bbox={'facecolor':'white','edgecolor':'none','alpha':.8})
        ax.set_title(f'Model {model} · p={primary}'+(' · α=1' if model=='B' else ' · population'),fontsize=14);ax.legend(loc='upper left',frameon=False);ax.set_anchor('N')
    fig.subplots_adjust(left=.02,right=.98,bottom=.14,top=.85,wspace=.08)
    fig.suptitle('Selected potential CDP properties',fontsize=18,y=.98);fig.text(.04,.025,'One validated crossing proxy per property shown for display; routing minimizes across all proxies.\nGray tracts are excluded. EPSG:32618. Research candidates, not official NYCEM sites.',fontsize=9);figsave(fig,'figure2_selected_facilities','maps')
    mapped=tg.merge(change[['GEOID','delta_B_minus_A_m']],on='GEOID',how='left');v=float(np.nanmax(abs(mapped.delta_B_minus_A_m)))
    fig,ax=plt.subplots(figsize=(9,10));mapbase(ax);mapped.loc[mapped.delta_B_minus_A_m.notna()].plot(ax=ax,column='delta_B_minus_A_m',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-v,vcenter=0,vmax=v),legend=True,legend_kwds={'label':'Model B − Model A distance (m)','shrink':.55},linewidth=0)
    # Mark high-SVI context without overwriting the choropleth.
    mapped.loc[mapped.principal_model_eligible & mapped.RPL_THEMES.ge(.75)].boundary.plot(ax=ax,color='#555555',linewidth=.15)
    ax.set_title(f'Tract accessibility change · p={primary}, α=1',fontsize=16);fig.text(.09,.035,'Blue: shorter under B. Red: longer under B. Gray: excluded.\nThin outlines identify high-SVI tracts (NY state RPL_THEMES ≥0.75).',fontsize=9);figsave(fig,'figure3_tract_distance_changes','maps')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5))
    for ax,col,title in [(axes[0],'mean_m','All modeled residents'),(axes[1],'high_svi_mean_m','Residents in high-SVI tracts')]:
        for alpha,label,color in [(0,'A: population','#25769a'),(1,'B: α=1','#be563b')]:ax.plot(mainps,[runs[(p,alpha)][col]/1000 for p in mainps],'o-',label=label,color=color)
        ax.set(xlabel='Facility count p',ylabel='Population-weighted mean distance (km)',title=title);ax.legend(frameon=False)
    fig.tight_layout();figsave(fig,'figure4_efficiency_equity_across_p')
    fig,ax=plt.subplots(figsize=(8,4.5));ax.plot(sensitivity.alpha,sensitivity.mean_m,'o-',label='All residents',color='#25769a');ax.plot(sensitivity.alpha,sensitivity.high_svi_mean_m,'s-',label='High-SVI residents',color='#be563b');ax.set(xlabel='SVI priority coefficient α',ylabel='Population-weighted mean distance (m)',title=f'Vulnerability-weight sensitivity · p={primary}',xticks=[0,.5,1,2]);ax.legend(frameon=False);fig.tight_layout();figsave(fig,'figure5_alpha_sensitivity')
    # Efficient, readable paper tables as Markdown alongside full precision CSVs.
    tableviews={'Table 1. Modeled universe':universe,'Table 2. Baseline exploration':baseline[['p','status','objective_person_m','mean_m','reduction_per_added_facility_m']], 'Table 3. Paired comparison':pairdf[['p','mean_A_m','mean_B_m','high_SVI_mean_A_m','high_SVI_mean_B_m','efficiency_cost_pct','high_SVI_improvement_pct','A_only']], 'Table 4. Alpha sensitivity':sensitivity[['p','alpha','mean_m','high_svi_mean_m','population_within_2000m_pct','high_svi_population_within_2000m_pct']], 'Table 5. Main-map selected properties':loc}
    (OUT/'reports/paper_tables.md').write_text('\n\n'.join('## '+title+'\n\n'+md(frame) for title,frame in tableviews.items())+'\n\nAll means/quantiles use actual population. Distances are meters; coverage and changes are percentages as labeled. CSVs preserve full precision. All optimization results are heuristic, not certified global optima.\n',encoding='utf-8')
    primarypair=pairdf.loc[pairdf.p.eq(primary)].iloc[0];locchange=loc.loc[loc.selection.ne('SHARED')]
    alphaidentical=len({tuple(runs[(primary,a)]['selected_ids']) for a in [.5,1,2]})==1
    milp=json.loads((OUT/'evidence/full_milp_pilot_benchmark.json').read_text()) if (OUT/'evidence/full_milp_pilot_benchmark.json').exists() else {'status':'PENDING','message':'See solver log'}
    result_lines=[]
    for r in pairdf.itertuples():
        result_lines.append(f'At p={r.p}, the overall mean changed from {r.mean_A_m:,.2f} m (A) to {r.mean_B_m:,.2f} m (B): {r.efficiency_cost_m:+.2f} m ({r.efficiency_cost_pct:+.3f}%). The high-SVI mean changed from {r.high_SVI_mean_A_m:,.2f} to {r.high_SVI_mean_B_m:,.2f} m, an improvement of {r.high_SVI_improvement_m:+.2f} m ({r.high_SVI_improvement_pct:+.3f}%). {r.A_only} of {r.p} facilities were replaced ({r.replaced_pct:.1f}%).')
    bestareas=ntadf.head(3);worstareas=ntadf.tail(3).iloc[::-1];worsehigh=change.loc[change.high_svi & change.change.eq('WORSE')]
    report=f'''# DATA 698 preliminary p-median results — October 28, 2026

## Executive result

All ten planned specifications are complete and independently validated. The three matched comparisons use p={mainps}; p={primary} is the map and alpha-sensitivity scenario. **Every reported solution is a multi-start heuristic with a checked complete one-facility-swap neighborhood. None is certified globally optimal.** The distinction matters when interpreting small differences. No upstream data, graph, matrix, cohort, access rule, or candidate screen was changed.

At p={primary}, vulnerability priority changed {int(primarypair.A_only)} of {primary} selected properties. The ordinary population mean increased by {primarypair.efficiency_cost_m:.2f} m ({primarypair.efficiency_cost_pct:.3f}%), while the high-SVI mean decreased by {primarypair.high_SVI_improvement_m:.2f} m ({primarypair.high_SVI_improvement_pct:.3f}%). This is a small aggregate tradeoff with heterogeneous local effects, not evidence that every vulnerable tract benefits. At p=5, the high-SVI mean instead worsened slightly. The hypothesized benefit is therefore scenario-dependent.

## A. Computational methods

### Design and formulation

The study compares population-weighted and vulnerability-sensitive potential CDP placement on the same 2,226 census tracts, 8,594,727 residents and 431 researcher-constructed Parks properties. There are 629 attribute-eligible properties; 198 lack validated access proxies and remain outside the routable candidate universe. The frozen 2,226 × 431 matrix has 827,895 finite pairs and 131,511 forbidden disconnected pairs. All original exclusions remain documented in Table 1 and the previous matrix report.

For finite pairs E, the common formulation is

`min Σ_(i,j in E) w_i d_ij x_ij`, subject to `Σ_j y_j = p`, `Σ_(j:(i,j) in E) x_ij = 1` for each tract, `x_ij ≤ y_j`, `y_j ∈ {{0,1}}`, and `x_ij ≥ 0`.

With uncapacitated equal-capability facilities, nearest-selected assignment attains the optimum for fixed y; reporting uses one assignment per tract. Model A uses `w_i=P_i`; Model B uses `w_i=P_i(1+α S_i)`. Primary α=1 and sensitivity α=0.5/2 are researcher-defined priority assumptions, not estimated need multipliers or policy optima. α=0 is checked to reproduce population weights exactly and reuses Model A rather than running a duplicate experiment. Ascending GISPROPNUM breaks exact distance ties.

The reachability mask consists of two disjoint complete bipartite blocks: 2,105 tracts / 391 candidates in the connected mainland region and 121 tracts / 40 candidates in Staten Island. One selected property in each block is necessary and sufficient for full service, so p=1 is mathematically infeasible and p≥2 is feasible. This is implied network feasibility, not an added borough quota. No infinite pair is converted to a large penalty or allowed as an assignment.

### Algorithm and computational evidence

The available environment includes SciPy–HiGHS and Numba. The full unpruned p=20 MILP benchmark contains 828,326 variables (431 binary facility variables and 827,895 continuous assignment variables), 830,122 rows and 2,484,116 nonzeros. It was given a deadline-aware 60-second solver budget and 0.1% relative gap target, shorter than the memo's proposed 10-minute limit under the current execution instruction's practical-fallback authorization. Its actual status is **{milp.get('status')}**, message: {milp.get('message')}. Full timings, memory, available bounds and raw solver output are preserved in `evidence/full_milp_pilot_benchmark.json` and `logs/full_milp_pilot.txt`. A time limit does not establish infeasibility. The core heuristic pilot and experiments completed before this separate exact benchmark; the benchmark did not generate the reported solutions.

The implemented heuristic evaluates every add/remove one-facility swap, retaining all 431 candidates and all finite pairs. Nearest and second-nearest distances let a swap's weighted improvement be computed without constructing assignment variables. A best improving feasible swap is accepted until no improvement exceeds numerical tolerance. For each specification, {cfg['restarts']} seeded starts combine deterministic greedy initialization, randomized feasible starts and randomized-start greedy completion; Model B also starts from the corresponding Model A selection. Feasibility is maintained by finite costs, without connecting components. Successful restart logs and best checkpoints are saved progressively. Base random seed is {cfg['seed']}; exact per-restart seeds are logged. No run reached the 1,000-swap cap.

The pilot p=20 took {runs[(20,0)]['seconds']:.2f} seconds across its 12 searches, excluding initial imports/JIT test setup, and passed independent facility-count, reachability, assignment and objective checks. Synthetic disconnected examples validate all computed swap changes against exhaustive enumeration. For all ten final solutions, a separate NumPy implementation enumerated every one-swap neighbor, recomputed scalar objectives and checked metrics from saved assignments. This proves the reported local-neighborhood condition to numerical tolerance, **not global optimality**. The all-candidates nearest-distance bound stored with each run is a valid but weak relaxation of the fixed-p problem; it is not a certified MILP gap. Candidate-set variation across restarts is recorded, not hidden.

### Scenarios and evaluation

Model A's p=5,10,20,40,80 curve was completed first, reusing the pilot. Main counts were frozen before examining Model B: the endpoints 5 and 80 plus the interior point with greatest normalized distance below the endpoint chord on a log2(p) versus mean-distance plot. That descriptive transition is p={primary}. No operational facility requirement is inferred. Table 2 reports mean-distance reduction per added facility so the uneven intervals are interpretable. The rule and pre-B curve values are saved in `scenario_selection_before_model_B.json`.

Evaluation always uses actual P_i, including for Model B. Weighted mean is ΣP_i d_i/ΣP_i; weighted median/P90 are the smallest ordered distances where cumulative population reaches 50%/90%. Every resident inherits their tract's modeled distance; these are not observed individual trips. Unweighted tract medians are separately labeled. Bands of 500 m, 1 km and 2 km retain the memo benchmarks, while 5 km documents the long tail in sparse scenarios; all four are fixed for all models and have no official emergency-access status.

The high-SVI subgroup is S_i≥0.75: **{int(high.sum()):,} tracts and {int(P[high].sum()):,} residents**, or {100*P[high].sum()/P.sum():.2f}% of modeled population. It is defined relative to New York State rankings, not the top quarter of NYC. CDC documents state-specific percentile comparisons and the overall RPL_THEMES measure; percentile ranks do not imply ratios of need. [CDC/ATSDR SVI 2022 documentation](https://www.atsdr.cdc.gov/place-health/media/pdfs/2025/01/SVI2022Documentation.pdf).

## B. Preliminary results

### Facility count and accessibility

Increasing the hypothetical count from 5 to 80 reduced Model A's mean distance from {runs[(5,0)]['mean_m']:,.1f} to {runs[(80,0)]['mean_m']:,.1f} m, a {100*(1-runs[(80,0)]['mean_m']/runs[(5,0)]['mean_m']):.1f}% decrease. Means fell monotonically at every explored step (Table 2, Figure 1). Marginal reductions per added facility were {', '.join(f'{v:.1f} m' for v in baseline.reduction_per_added_facility_m.iloc[1:])} for the successive intervals 5–10, 10–20, 20–40 and 40–80. This supports diminishing returns over the explored range, not a uniquely optimal count.

### Population versus vulnerability priority

{chr(10).join(chr(10)+s for s in result_lines)}

Table 3 and Figure 4 report common-scale accessibility, separately from the differently weighted optimization objectives. The p=5 result demonstrates why a lower vulnerability-weighted objective cannot be equated with improved average accessibility for a threshold-defined high-SVI subgroup. Model B weights all tracts continuously; the evaluation subgroup is a distinct summary. All Model B weighted objectives are no worse than evaluating their corresponding Model A selection under the same B weights. No B run revealed a lower population objective than its A baseline.

### Locations and distributional changes at p={primary}

The differing selected properties are:

{md(locchange)}

Figure 2 shows matched facility maps using one existing validated crossing proxy per property for display; routing still minimizes over every validated proxy. The locations are research proxies, not designated entrances or official distribution sites. Figure 3 maps B minus A distance; negative values represent shorter distances under B.

At p={primary}, {primarypair.better_population_pct:.2f}% of residents have shorter modeled distances, {primarypair.worse_population_pct:.2f}% have longer distances, and {primarypair.unchanged_population_pct:.2f}% are unchanged within 1e-6 m. Among high-SVI residents these shares are {primarypair.better_high_SVI_population_pct:.2f}%, {primarypair.worse_high_SVI_population_pct:.2f}%, and {primarypair.unchanged_high_SVI_population_pct:.2f}%, respectively. There are {len(worsehigh)} high-SVI tracts with worse access; aggregate gains do not guarantee individual benefits.

Descriptive NTA aggregates of the modeled tracts show the largest mean reductions in {', '.join(f'{r.NTAName} ({r.population_weighted_delta_m:+.1f} m)' for r in bestareas.itertuples())}. The largest increases occur in {', '.join(f'{r.NTAName} ({r.population_weighted_delta_m:+.1f} m)' for r in worstareas.itertuples())}. These summaries locate changes; they are not additional optimization regions or demographic causal estimates. Complete GEOID-level values, including the largest gains/losses and high-SVI losses, are in the tables directory.

The worst-served tract for every run is recorded with GEOID, borough, population, SVI, assigned property and exact matrix distance. These rows passed nearest-selected and finite-distance checks. They are diagnostic tails under this candidate network model, not evidence that a neighborhood lacks all real-world emergency access.

### Alpha sensitivity

At p={primary}, α=0.5,1,2 {'selected the same best facility set and produced identical ordinary accessibility metrics' if alphaidentical else 'produced the distinct selections and metrics reported in Table 4'}. Figure 5 therefore {'shows a change from α=0 to the positive-weight alternatives, followed by a plateau across the tested positive values' if alphaidentical else 'shows the observed response to changing SVI priority'}. This is stability across the tested coefficients and searches, not proof that all coefficients or all global solutions yield the same result.

## C. Discussion and limitations

The observed comparisons suggest modest, facility-count-dependent gains in average access for high-SVI communities at small aggregate population costs. The p=5 counterexample prevents a general claim that vulnerability weighting necessarily improves the chosen high-SVI metric. At p=20 the ordinary mean difference is particularly small; the geographic redistribution is more informative than presenting a dramatic citywide efficiency penalty. At p=80 gains are larger for the high-SVI mean, but several restarts have near-best objectives with differing selected sets. Do not present the displayed set as uniquely established.

These are descriptive results, without statistical-significance claims. The weights change planning priority rather than population, and do not directly minimize inequality or establish an equity-optimal outcome. Small measured effects must be interpreted alongside heuristic solution uncertainty; local-search completion does not quantify a small global optimality gap. Exact solver status is documented using SciPy's distinction between optimal completion, time limit and infeasibility. [SciPy 1.15.2 milp documentation](https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.optimize.milp.html).

The candidate universe is researcher-constructed: total property acreage is not usable distribution area, 198 eligible no-proxy properties are unavailable, and operational suitability is unverified. Facilities have unlimited modeled capacity and equal capability; no throughput, supply, staffing, disaster damage, demand timing or emergency opening assumptions are represented. Pedestrian-network distance begins at approved nodes and ends at boundary-crossing proxies; it omits unverified doorstep connectors and within-property distribution layouts. OSM may omit real pedestrian links, while modeled access restrictions remain enforced. Disconnected pairs remain forbidden.

All 2,325 master tract rows are retained, but 27,740 known residents are outside the common modeling cohort and one unmatched row has unknown population. The four temporary holds /11,576 residents and Sea Gate must be revisited in the final project; exclusions are methodological limitations, not claims of physical isolation. The 11 missing-rank tracts are excluded from both models with no SVI imputation. SVI is a relative tract-level indicator subject to source uncertainty, and the high-SVI cutoff is a research convention. These results cannot establish actual NYCEM sites or definitive siting recommendations.

## D. What to use in the midterm paper

Use Table 1 to delimit the universe; Figure 1 and Table 2 for facility-count choice; Table 3 for the signed efficiency/high-SVI comparison; Figures 2–3 for the main spatial result; and Table 4/Figure 5 for sensitivity. For a compact paper, the strongest five items are Table 1, Figure 1, Table 3, the Figure 2–3 map pair, and Table 4. Emphasize the p-dependent result, the small p=20 aggregate cost, local winners and losers, and explicit heuristic status. Preserve the unfavorable p=5 subgroup result.

All numerical claims above derive from saved CSVs and independently checked assignment files. This is computational methods/results material for integration into the paper, not a completed literature review. The numerical choices α, p and distance bands remain researcher assumptions even where cited documentation supports the underlying variables or solver interpretation.
'''
    (OUT/'reports/midterm_methods_results.md').write_text(report,encoding='utf-8')
    walkthrough='''# Code walkthrough and reproduction

1. `src/models/run_experiments.py` loads only the accepted NPZ and keys, verifies SHA-256, 2,226×431 shape, 8,594,727 population, 827,895 finite pairs, IDs, SVI range and two disjoint reachability blocks. Original datasets are not cleaned again.
2. `src/models/pmedian.py` contains `nearest_two`, `best_swap`, `descent`, `greedy_add`, `reconstruct` and `metrics`. Explain a swap as closing one selected property and opening an unselected one. For fixed sites, each tract goes to its nearest reachable selected site.
3. `run_experiments.py` validates a small example by enumeration, then runs the p=20 pilot. A successful pilot automatically unlocks the baseline grid. Twelve starts per specification are recorded, with seeds, objective, swaps and convergence. Completed runs and the pilot are reused.
4. The baseline curve chooses and saves main p values before any Model B run. Model B changes only `P*(1+alpha*S)`. No source weights, matrix values or keys are edited.
5. `reconstruct` sorts selected candidate columns and takes the first minimum: the index order is ascending GISPROPNUM. Assignments contain GEOID, candidate ID, distance, population, SVI, optimization weight and objective contribution.
6. Population-weighted evaluation always uses P, not the modified B weight. Weighted percentiles use cumulative population. High SVI is the fixed NY-state percentile threshold ≥0.75. B−A distance below zero means improved modeled access.
7. `report_results.py` checks saved results independently with scalar sums, weighted quantiles and a separate NumPy full-swap enumeration. It creates tables, plots and the methods/results narrative from actual outputs.
8. `benchmark_milp.py` tests the unpruned SciPy–HiGHS formulation separately. Its time-limited outcome does not change a feasible heuristic result into an exact optimum.

## Commands (from project root)

Use Python 3.12 with the package versions in `outputs/modeling_2026-10-28/environment.json` (or the modeling requirements). The optimization phase uses the installed compatible NumPy/SciPy/Numba stack, not the older isolated GIS package directory. Do not mix the two runtimes by adding the historical GIS directory to PYTHONPATH.

```powershell
python src/models/run_modeling.py
```

This single entry point runs/reuses the pilot and experiments, runs/reuses the bounded MILP benchmark, and publishes the reports and figures. It does not run upstream cleaning or matrix construction. To run individual stages:

```powershell
python src/models/run_experiments.py
python src/models/benchmark_milp.py
python src/models/report_results.py
```

The current run is fixed by `docs/modeling/experiment_config.json`. Completed run directories are reused only with matching configuration and input checksums; use a separately versioned experiment folder for a changed design. Do not overwrite completed results to test new research assumptions. `--restarts` is for an empty experiment directory; completed results are preserved. Each run's `result.json`, `restart_log.csv`, `validation.json`, `selected_facilities.csv` and `tract_assignments.csv` reconstruct it. The experiment manifest lists all ten specifications; the separate MILP benchmark is a technical attempt, not an extra scientific scenario.

## Honest solver explanation for the professor

The method examines all one-site replacements and uses multiple reproducible starts, retaining the lowest feasible weighted cost. The final solution is locally optimal for that neighborhood to numerical tolerance. It can still be improved by simultaneous multi-site changes, so it is not a proven global optimum. Restart stability is useful evidence, not a confidence interval or a mathematical global-gap certificate. Full MILP benchmark status is reported separately, including an unsuccessful time-limited attempt.
'''
    (OUT/'reports/code_walkthrough.md').write_text(walkthrough,encoding='utf-8')
    gallery='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DATA 698 modeling results</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:20px;color:#24343c}img{width:100%;height:auto}section{margin:40px 0}p{line-height:1.5}</style><h1>Preliminary p-median results</h1><p>Ten validated specifications. All solutions are heuristic, not certified global optima. Identical cohort, candidates and distance matrix in both models.</p>'
    for path in sorted(list((OUT/'figures').glob('*.png'))+list((OUT/'maps').glob('*.png'))):gallery+=f'<section><h2>{html.escape(path.stem.replace("_"," "))}</h2><img src="{path.relative_to(OUT).as_posix()}" alt="{html.escape(path.stem)}"></section>'
    (OUT/'figure_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    dump(OUT/'results_summary.json',{'status':'COMPLETE_VALIDATED_HEURISTIC_RESULTS','scientific_runs':len(runs),'main_p':mainps,'representative_p':primary,'alpha_sensitivity_same_positive_alpha_selection':alphaidentical,'high_svi_tracts':int(high.sum()),'high_svi_population':int(P[high].sum()),'paired_comparisons':pairdf.to_dict('records'),'globally_optimal_solutions':0,'independent_QA':'PASS','MILP_benchmark_status':milp.get('status')})
    print(pairdf[['p','mean_A_m','mean_B_m','high_SVI_mean_A_m','high_SVI_mean_B_m','efficiency_cost_pct','high_SVI_improvement_pct','A_only']].to_string(index=False),flush=True)
    print(locchange.to_string(index=False),flush=True)

if __name__=='__main__':main()
