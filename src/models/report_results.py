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
        # Recheck every swap independently of the Numba implementation.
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
        # Count residents, rather than tracts, when comparing shorter and longer trips.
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
    nta=[]
    for (borough,name),g in change.groupby(['borough','NTAName']):nta.append({'borough':borough,'NTAName':name,'modeled_population':int(g.E_TOTPOP.sum()),'population_weighted_delta_m':float(np.average(g.delta_B_minus_A_m,weights=g.E_TOTPOP))})
    ntadf=pd.DataFrame(nta).sort_values('population_weighted_delta_m');save(ntadf,'descriptive_NTA_change_summary.csv')
    worst=pd.concat([assign[k].loc[[assign[k].distance_m.idxmax()]].assign(run_id=r['run_id'],p=k[0],alpha=k[1]) for k,r in runs.items()],ignore_index=True)
    worst=worst.merge(tg[['GEOID','NTAName']],on='GEOID',validate='many_to_one');save(worst,'worst_served_tracts_all_runs.csv')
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
    mapped.loc[mapped.principal_model_eligible & mapped.RPL_THEMES.ge(.75)].boundary.plot(ax=ax,color='#555555',linewidth=.15)
    ax.set_title(f'Tract accessibility change · p={primary}, α=1',fontsize=16);fig.text(.09,.035,'Blue: shorter under B. Red: longer under B. Gray: excluded.\nThin outlines identify high-SVI tracts (NY state RPL_THEMES ≥0.75).',fontsize=9);figsave(fig,'figure3_tract_distance_changes','maps')
    fig,axes=plt.subplots(1,2,figsize=(10,4.5))
    for ax,col,title in [(axes[0],'mean_m','All modeled residents'),(axes[1],'high_svi_mean_m','Residents in high-SVI tracts')]:
        for alpha,label,color in [(0,'A: population','#25769a'),(1,'B: α=1','#be563b')]:ax.plot(mainps,[runs[(p,alpha)][col]/1000 for p in mainps],'o-',label=label,color=color)
        ax.set(xlabel='Facility count p',ylabel='Population-weighted mean distance (km)',title=title);ax.legend(frameon=False)
    fig.tight_layout();figsave(fig,'figure4_efficiency_equity_across_p')
    fig,ax=plt.subplots(figsize=(8,4.5));ax.plot(sensitivity.alpha,sensitivity.mean_m,'o-',label='All residents',color='#25769a');ax.plot(sensitivity.alpha,sensitivity.high_svi_mean_m,'s-',label='High-SVI residents',color='#be563b');ax.set(xlabel='SVI priority coefficient α',ylabel='Population-weighted mean distance (m)',title=f'Vulnerability-weight sensitivity · p={primary}',xticks=[0,.5,1,2]);ax.legend(frameon=False);fig.tight_layout();figsave(fig,'figure5_alpha_sensitivity')
    tableviews={'Table 1. Modeled universe':universe,'Table 2. Baseline exploration':baseline[['p','status','objective_person_m','mean_m','reduction_per_added_facility_m']], 'Table 3. Paired comparison':pairdf[['p','mean_A_m','mean_B_m','high_SVI_mean_A_m','high_SVI_mean_B_m','efficiency_cost_pct','high_SVI_improvement_pct','A_only']], 'Table 4. Alpha sensitivity':sensitivity[['p','alpha','mean_m','high_svi_mean_m','population_within_2000m_pct','high_svi_population_within_2000m_pct']], 'Table 5. Main-map selected properties':loc}
    (OUT/'reports/paper_tables.md').write_text('\n\n'.join('## '+title+'\n\n'+md(frame) for title,frame in tableviews.items())+'\n\nAll means/quantiles use actual population. Distances are meters; coverage and changes are percentages as labeled. CSVs preserve full precision. All optimization results are heuristic, not certified global optima.\n',encoding='utf-8')
    locchange=loc.loc[loc.selection.ne('SHARED')]
    alphaidentical=len({tuple(runs[(primary,a)]['selected_ids']) for a in [.5,1,2]})==1
    milp=json.loads((OUT/'evidence/full_milp_pilot_benchmark.json').read_text()) if (OUT/'evidence/full_milp_pilot_benchmark.json').exists() else {'status':'PENDING','message':'See solver log'}
    gallery='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DATA 698 modeling results</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:20px;color:#24343c}img{width:100%;height:auto}section{margin:40px 0}p{line-height:1.5}</style><h1>Preliminary p-median results</h1><p>Ten validated specifications. All solutions are heuristic, not certified global optima. Identical cohort, candidates and distance matrix in both models.</p>'
    for path in sorted(list((OUT/'figures').glob('*.png'))+list((OUT/'maps').glob('*.png'))):gallery+=f'<section><h2>{html.escape(path.stem.replace("_"," "))}</h2><img src="{path.relative_to(OUT).as_posix()}" alt="{html.escape(path.stem)}"></section>'
    (OUT/'figure_gallery.html').write_text(gallery+'</html>',encoding='utf-8')
    dump(OUT/'results_summary.json',{'status':'COMPLETE_VALIDATED_HEURISTIC_RESULTS','scientific_runs':len(runs),'main_p':mainps,'representative_p':primary,'alpha_sensitivity_same_positive_alpha_selection':alphaidentical,'high_svi_tracts':int(high.sum()),'high_svi_population':int(P[high].sum()),'paired_comparisons':pairdf.to_dict('records'),'globally_optimal_solutions':0,'independent_QA':'PASS','MILP_benchmark_status':milp.get('status')})
    print(pairdf[['p','mean_A_m','mean_B_m','high_SVI_mean_A_m','high_SVI_mean_B_m','efficiency_cost_pct','high_SVI_improvement_pct','A_only']].to_string(index=False),flush=True)
    print(locchange.to_string(index=False),flush=True)

if __name__=='__main__':main()
