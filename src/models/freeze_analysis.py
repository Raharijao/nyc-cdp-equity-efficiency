from pathlib import Path
import json
import re
import shutil
import hashlib
import zipfile
import sys
import os

os.environ['MPLCONFIGDIR'] = str(Path('work/freeze_matplotlib').resolve())
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import final_figures as figures
from pmedian import metrics

ROOT = Path('outputs')
SOURCE = ROOT / 'final_analysis_2026-12-12'
OLD = ROOT / 'modeling_2026-10-28'
BASE = ROOT / 'approved_midterm_matrix_2026-10-25'
DEST = ROOT / 'final_analysis_frozen_2026-12-13'
T, F, Q = DEST/'tables', DEST/'figures', DEST/'qa'
PAPER = Path('docs/submission/tables')
MODELS = ['A','Linear','Cubic','Quintic']
COUNTS = [5,20,80]
NAMES = ['Model A','Linear B','SVI³','SVI⁵']
INK, RULE, MUTED = figures.INK, figures.RULE, figures.MUTED


def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(p):
    return pd.read_csv(p,dtype={'GEOID':str},float_precision='round_trip')


def write(obj, path):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def verify_source():
    for rel,h in json.loads((SOURCE/'checksums.json').read_text()).items():
        assert sha(SOURCE/rel)==h, rel
    receipts = json.loads((SOURCE/'qa/input_checksums.json').read_text())
    for path,h in receipts.items():
        assert sha(path)==h,path
    for path,h in json.loads((SOURCE/'qa/saved_results_check.json').read_text())['code_checksums'].items():
        assert sha(path)==h,path
    return len(receipts)


def saved_results():
    tr=read(T/'tract_deciles.csv')
    names=read(OLD/'tables/tract_changes_p020.csv')[['GEOID','NTAName']]
    tr=tr.merge(names,on='GEOID',validate='one_to_one',how='left')
    P,S=tr.E_TOTPOP.to_numpy(),tr.RPL_THEMES.to_numpy()
    high=S>=.75
    masks=[np.ones(len(P),bool),high,tr.decile.to_numpy()==10]
    a=read(T/'tract_assignments.csv')
    sites=read(T/'selected_sites.csv')
    runs=read(T/'model_comparison.csv').set_index(['p','model'])
    tails=read(T/'p90_comparison.csv').set_index(['p','model'])
    logs=read(T/'multistart_summary.csv').set_index(['p','model'])
    with np.load(BASE/'preliminary_walking_distance_m.npz',allow_pickle=False) as z:
        D, geo, ids=z['distance_m'],z['GEOID'],z['GISPROPNUM']
    assert np.array_equal(geo,tr.GEOID) and P.sum()==8594727
    assert np.array_equal(pd.qcut(S,10,labels=False)+1,tr.decile)
    parks=read(BASE/'tables/candidate_property_index.csv').set_index('park_property_id')
    summary, combined, worst, pairs, overlap, selections, comparison=[],[],[],[],[],[],[]
    for p in COUNTS:
        dist, selected, chosen = {}, {}, {}
        for k,model in zip([0,1,3,5],MODELS):
            key=p,model
            sub=a[(a.p==p)&(a.model==model)]
            chosen[model]=sub.assigned_site.to_numpy()
            idx=sites.loc[(sites.p==p)&(sites.model==model),'park_property_id']
            selected[model]=set(idx)
            ix=np.flatnonzero(np.isin(ids,idx))
            assert len(ix)==p==len(idx) and np.array_equal(sub.GEOID,geo)
            d=D[:,ix].min(axis=1)
            assert np.isfinite(d).all() and np.allclose(sub.distance_m,d,rtol=0,atol=1e-8)
            assert np.array_equal(chosen[model],ids[ix[D[:,ix].argmin(axis=1)]])
            dist[model]=d
            baseline=dist['A']
            assert np.allclose(sub.change_vs_A_m,d-baseline,atol=1e-8,rtol=0)
            info=logs.loc[key]
            starts=read(DEST/'starts'/f'p{p:03}_{model}.csv')
            best=starts.objective.idxmin()
            assert len(starts)==1000 and starts.loc[best,'selected_ids']==info.best_set==';'.join(ids[ix])
            assert (starts.selected_ids==info.best_set).sum()==info.best_set_hits
            assert starts.selected_ids.nunique()==info.unique_final_sets
            w=P*(1+S**k) if k else P
            assert np.isclose(w@d,info.best,rtol=1e-12)
            assert np.isclose(starts.objective.min(),info.best,rtol=1e-12)
            numbers=metrics(d,P,S,[500,1000,2000,5000])
            row=dict(p=p,model=model,alpha=int(k>0),exponent=k,restarts=1000,
                     objective_person_m=info.best,**numbers)
            summary.append(row)
            r=runs.loc[key]
            assert np.isclose(r.median_m,numbers['median_population_weighted_m'])
            assert r.replaced_vs_A==len(selected[model]-selected['A'])
            for col,mask in [('shorter',d-baseline < -1e-6),('longer',d-baseline > 1e-6),('unchanged',abs(d-baseline)<=1e-6)]:
                assert P[mask].sum()==r[col+'_population']
            item=dict(p=p,model=model)
            for group,mask in zip(['overall','high_svi','decile10'],masks):
                for stat in ['mean','p90']:
                    def calc(values):
                        return (np.average(values[mask],weights=P[mask]) if stat=='mean' else
                                np.quantile(values[mask],.9,weights=P[mask],method='inverted_cdf'))
                    value,delta=calc(d),calc(d)-calc(baseline)
                    col=group+'_'+stat
                    item[col+'_m']=value
                    item[col+'_change_m']=delta
                    ref=r if stat=='mean' else tails.loc[key]
                    assert abs(value-ref['mean_m' if col=='overall_mean' else col+'_m'])<1e-7
                    assert abs(delta-ref[col+'_change_m'])<1e-7
            combined.append(item)
            sel=parks.loc[ids[ix]].reset_index()
            sel.insert(0,'model',model)
            sel.insert(0,'p',p)
            selections.append(sel)
            i=d.argmax()
            worst.append(dict(p=p,model=model,**tr.iloc[i].to_dict(),candidate_id=chosen[model][i],distance_m=d[i]))
        A,B=dist['A'],dist['Linear']
        delta=B-A
        change=tr.copy()
        change['distance_A_m'],change['distance_B_m'],change['delta_B_minus_A_m']=A,B,delta
        change['candidate_A'],change['candidate_B']=chosen['A'],chosen['Linear']
        change['change']=np.select([delta < -1e-6,delta > 1e-6],['BETTER','WORSE'],'UNCHANGED')
        change.to_csv(T/f'tract_changes_p{p:03}.csv',index=False)
        sa,sb=selected['A'],selected['Linear']
        for pid in sorted(sa|sb):
            park=parks.loc[pid]
            overlap.append(dict(p=p,park_property_id=pid,property_name=park.display_name,borough=park.borough,
                           selection='SHARED' if pid in sa&sb else 'A_ONLY' if pid in sa else 'B_ONLY'))
        pair=dict(p=p,facilities_shared=len(sa&sb),A_only=len(sa-sb),B_only=len(sb-sa),replaced_pct=100*len(sa-sb)/p)
        for prefix,mask in zip(['overall','high_svi'],masks):
            pop=P[mask]
            for metric in ['mean','median','p90']:
                def measure(u):
                    return np.average(u[mask],weights=pop) if metric=='mean' else np.quantile(
                        u[mask],.5 if metric=='median' else .9,weights=pop,method='inverted_cdf')
                x,y=measure(A),measure(B)
                col=prefix+'_'+metric
                pair.update({col+'_A_m':x,col+'_B_m':y,col+'_change_m':y-x,col+'_change_pct':100*(y/x-1)})
            for band in [500,1000,2000,5000]:
                x,y=[100*pop[u[mask]<=band].sum()/pop.sum() for u in [A,B]]
                col=f'{prefix}_within_{band}m'
                pair.update({col+'_A_pct':x,col+'_B_pct':y,col+'_change_pp':y-x})
            for label in ['BETTER','WORSE','UNCHANGED']:
                pair[prefix+'_'+label.lower()+'_pct']=100*pop[change.change.to_numpy()[mask]==label].sum()/pop.sum()
        pairs.append(pair)
        comparison.append(dict(p=p,alpha=1,B_population_objective_minus_A=P@delta,
                               B_weighted_objective_minus_A_set=(P*(1+S))@delta))
    df=pd.DataFrame(summary)
    df.to_csv(T/'all_run_metrics.csv',index=False)
    df[df.model.isin(['A','Linear'])].to_csv(T/'table3_main_run_metrics.csv',index=False)
    pd.DataFrame(worst).to_csv(T/'worst_served_tracts_all_runs.csv',index=False)
    pd.concat(selections).to_csv(T/'table5_selected_candidate_facilities.csv',index=False)
    pd.DataFrame(overlap).to_csv(T/'facility_overlap_and_changes.csv',index=False)
    pd.DataFrame(comparison).to_csv(T/'cross_objective_quality_checks.csv',index=False)
    pairs=pd.DataFrame(pairs)
    pairs.to_csv(T/'table3_paired_A_B_comparison.csv',index=False)
    combined=pd.DataFrame(combined)
    combined.to_csv(T/'combined_mean_p90.csv',index=False)
    baseline=df[df.model=='A'].copy()
    old=read(OLD/'tables/table2_exploratory_p.csv')
    old=old[old.p.isin([10,40])].copy()
    old['exponent']=0
    curve=pd.concat([baseline,old[baseline.columns]]).sort_values('p').reset_index(drop=True)
    curve['mean_reduction_m']=-curve.mean_m.diff()
    curve['reduction_per_added_facility_m']=curve.mean_reduction_m/curve.p.diff()
    curve.to_csv(T/'table2_exploratory_p.csv',index=False)
    return curve,pairs,combined,logs

def plots(curve,pairs,combined,logs):
    figures.OUT,figures.F,figures.T=DEST,F,T
    figures.histogram()
    figures.tables()
    fig,axes=plt.subplots(1,2,figsize=(11.4,5))
    fig.subplots_adjust(left=.078,bottom=.21,top=.755,right=.976,wspace=.29)
    fig.text(.04,.895,'Mean walking distance falls as more sites open',weight='bold',fontsize=18)
    ax=axes[0]
    x=np.arange(5)
    ax.plot(x,curve.mean_km,'o-',lw=2.3,color='#006C89')
    ax.set(xticks=x,xticklabels=curve.p,ylim=(0,5.15),ylabel='Mean distance (km)',xlabel='Number of sites')
    for i,v in enumerate(curve.mean_km):
        ax.text(i,v+.24,f'{v:.3f}',ha='center',fontsize=10)
    ax.set_xlim(-.35,4.35)
    ax.set_title('Population-weighted mean under Model A',fontsize=12)
    ax=axes[1]
    labels=[f'{a}–{b}' for a,b in zip(curve.p[:-1],curve.p[1:])]
    bars=ax.bar(labels,curve.reduction_per_added_facility_m[1:],width=.67,color='#317E81')
    ax.bar_label(bars,fmt='%.2f',padding=4)
    ax.set(ylabel='Reduction per added site (m)',xlabel='Facility count interval',ylim=(0,315))
    ax.set_title('Average gain from each additional site',fontsize=12)
    for ax in axes:
        ax.grid(axis='y',color=RULE,linewidth=.6)
        ax.set_axisbelow(True)
        ax.tick_params(length=0,pad=5)
    fig.text(.04,.035,'Model A used 1,000 starts at 5, 20 and 80 sites. The exploratory 10- and 40-site results retain the original 12 starts.',color=MUTED,fontsize=10)
    figures.save(fig,'figure1_accessibility_vs_p')

    fig,axes=plt.subplots(1,2,figsize=(11.4,4.9))
    fig.subplots_adjust(left=.09,right=.92,bottom=.23,top=.72,wspace=.45)
    fig.text(.04,.89,'How linear SVI weighting changes mean walking distance',fontsize=18,weight='bold')
    fig.text(.04,.795,'Model B minus Model A in meters. Negative values indicate shorter walks.',fontsize=11)
    for ax,group,title in zip(axes,['overall','high_svi'],['All modeled residents','Residents in high-SVI tracts']):
        vals=pairs[group+'_mean_change_m'].to_numpy()
        y=np.arange(3)
        ax.axvline(0,color=INK,lw=.9)
        ax.barh(y,vals,color=['#006C89' if x<0 else '#BE5428' for x in vals],height=.48)
        for i,v in enumerate(vals):
            ax.annotate(figures.signed(v),(v,i),textcoords='offset points',xytext=(5 if v>0 else -5,0),
                        va='center',ha='left' if v>0 else 'right',weight='bold')
        ax.set(yticks=y,yticklabels=[f'{p} sites' for p in COUNTS],xlabel='Mean change (m)')
        ax.set_xlim((-0.2,3.1) if group=='overall' else (-62,15))
        ax.invert_yaxis()
        ax.set_title(title,fontsize=12,pad=9)
        ax.tick_params(length=0,pad=5)
    fig.text(.04,.042,'The panels use different scales. High SVI means a New York State rank of at least 0.75. All means use population weights.',fontsize=10,color=MUTED)
    figures.save(fig,'figure4_efficiency_equity_across_p')

    fig,axes=plt.subplots(2,2,figsize=(11.8,7.7))
    fig.subplots_adjust(top=.79,left=.085,right=.975,bottom=.17,hspace=.53,wspace=.18)
    fig.text(.04,.925,'Search results across 1,000 starts per model at 80 sites',fontsize=18,weight='bold')
    fig.text(.04,.87,'Each bar counts starts by percentage above that model’s lowest observed objective. Lower values indicate better solutions.',fontsize=10.5)
    bins=np.arange(26)*.05
    bin_data=[]
    for ax,model,label in zip(axes.flat,MODELS,NAMES):
        obj=read(DEST/'starts'/f'p080_{model}.csv').objective
        v=(obj/obj.min()-1)*100
        counts,_,_=ax.hist(v,bins=bins,color=figures.COLORS[model],rwidth=.88)
        assert counts.sum()==1000
        for a,b,n in zip(bins,bins[1:],counts):
            bin_data.append(dict(model=model,from_pct=a,to_pct=b,starts=int(n)))
        row=logs.loc[80,model]
        ax.set_title(label,weight='bold',loc='left',fontsize=12)
        ax.set_xlim(-.02,1.27)
        assert counts.max() <= 450
        ax.set_ylim(0,450)
        ax.set_xticks(np.arange(6)/4)
        ax.xaxis.set_major_formatter(PercentFormatter(100,2))
        ax.grid(axis='y',color=RULE,linewidth=.6)
        ax.set_axisbelow(True)
        ax.set_ylabel('Starts')
        ax.tick_params(length=0,pad=5)
        ax.text(.965,.88,f'{int(row.best_set_hits)} starts found the best set\n{int(row.unique_final_sets)} distinct final sets',
                ha='right',va='top',fontsize=10,transform=ax.transAxes)
    fig.text(.52,.087,'Percentage above the best observed objective within each model',ha='center',fontsize=11,weight='bold')
    fig.text(.04,.027,'The first bin includes near-best solutions. The annotations count exact site-set matches. Global optimality remains unproven.',fontsize=10,color=MUTED)
    figures.save(fig,'p80_robustness_histogram')
    pd.DataFrame(bin_data).to_csv(T/'p80_histogram_bins.csv',index=False)

    rows=[]
    for r in combined.to_dict('records'):
        row=[str(r['p']) if r['model']=='A' else '',figures.NAMES[r['model']]]
        for group in ['overall','high_svi','decile10']:
            for stat in ['mean','p90']:
                prefix=group+'_'+stat
                val=r[prefix+'_m']
                change=r[prefix+'_change_m']
                row.append(f'{val:,.1f}' if r['model']=='A' else figures.signed(change))
        rows.append(row)
    figures.paper_table('combined_mean_p90','Mean and P90 walking distances by population group',
        'Bold rows show Model A distances in meters. Other rows show changes from A at the same site count.',
        ['Sites','Model','All mean','All P90','High-SVI mean','High-SVI P90','D10 mean','D10 P90'],
        [.47,1.24,3.34,4.49,6.35,8.04,9.48,10.99],rows,
        ['Negative values indicate shorter walks. P90 is the distance within which 90% of the group’s population can reach a site.',
         'High SVI includes state ranks ≥ 0.75. D10 contains the 223 highest-ranked NYC tracts in the study.',
         'All statistics use population weights. Changes use unrounded distances.'],4,6.82)
    rows=[]
    for r in pairs.itertuples():
        rows.append([str(r.p),f'{r.overall_mean_A_m:,.1f} → {r.overall_mean_B_m:,.1f}',
                     f'{r.high_svi_mean_A_m:,.1f} → {r.high_svi_mean_B_m:,.1f}',
                     figures.signed(r.overall_mean_change_m),figures.signed(r.high_svi_mean_change_m),
                     f'{r.A_only} of {r.p}'])
    headers=['Sites','Overall A → B','High SVI A → B','Overall Δ','High-SVI Δ','Replaced']
    pd.DataFrame(rows,columns=headers).to_csv(T/'table3_paired_comparison_rounded.csv',index=False,encoding='utf-8-sig')
    figures.paper_table('table3_paired_comparison','Population and linear vulnerability weighting',
        'Population-weighted mean walking distances in meters. Each change is linear Model B minus Model A.',
        headers,[.48,1.47,5.75,7.32,9.17,10.93],rows,
        ['High SVI includes state ranks ≥ 0.75. Site counts show how many selected properties differ between the two models.',
         'Changes use unrounded values. Negative changes indicate shorter walks.'],4,3.37)

def build():
    assert not (DEST/'SHA256SUMS.txt').exists(), 'Use a new version for future revisions.'
    n=verify_source()
    for folder in ['starts','qa','tables','figures']:
        shutil.copytree(SOURCE/folder,DEST/folder,dirs_exist_ok=True)
    shutil.copy2(SOURCE/'search_config.json',DEST)
    for folder in ['maps','figures']:
        for path in (OLD/folder).glob('figure[235]_*'):
            shutil.copy2(path,F/path.name)
    for path in (OLD/'tables').glob('*.csv'):
        if path.stem.startswith(('table1_','table4_','largest_tract','high_SVI_tracts','descriptive_NTA')):
            shutil.copy2(path,T/path.name)
    for path in PAPER.glob('*.csv'):
        if not path.name.startswith('table3'):
            shutil.copy2(path,T/path.name)
    shutil.copy2(Q/'solution_validation.csv',T/'independent_solution_validation.csv')
    curve,pairs,combined,logs=saved_results()
    plots(curve,pairs,combined,logs)
    print('Verified',n,'protected files and rebuilt tables and plots')
    print(pairs.iloc[-1].to_string())
    print(curve[['p','mean_m','reduction_per_added_facility_m']].to_string())
    print(read(T/'worst_served_tracts_all_runs.csv').tail(4)[['model','distance_m']])
    print('percent decline',100*(1-curve.mean_m.iloc[-1]/curve.mean_m.iloc[0]))


def handoff():
    summary=(SOURCE/'FINAL_ANALYSIS_SUMMARY.md').read_text(encoding='utf-8')
    summary=summary.replace('December 12, 2026 · DATA 698','Frozen December 13, 2026 · DATA 698')
    summary=summary.replace('The high-SVI mean reduction under linear B grew from 34.5 to 44.8 m.',
        'Linear B shortened the high-SVI mean by 44.8 m relative to the improved A set.')
    summary=summary.replace('## Results and replication','## Results and replication\n\n[Combined mean and P90](figures/combined_mean_p90.png) · [80-site robustness](figures/p80_robustness_histogram.png) · [Final comparison](figures/table3_paired_comparison.png)')
    (DEST/'FINAL_ANALYSIS_SUMMARY.md').write_text(summary,encoding='utf-8')
    names={'combined_mean_p90':'Mean and P90 by population group','p80_robustness_histogram':'Robustness at 80 sites',
           'table3_paired_comparison':'Population and linear SVI weighting','figure1_accessibility_vs_p':'Baseline accessibility',
           'figure4_efficiency_equity_across_p':'Mean changes by facility count','p90_table':'P90 levels and changes',
           'multistart_histogram':'All 12 search distributions','p20_decile_changes':'Mean changes by decile',
           'p20_decile10_table':'Highest decile at 20 sites','figure2_selected_facilities':'Selected sites at 20 facilities',
           'figure3_tract_distance_changes':'Tract-level change at 20 sites','figure5_alpha_sensitivity':'Original coefficient sensitivity at 20 sites'}
    gallery=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NYC CDP final results</title><style>body{font:16px system-ui;color:#102e44;max-width:1140px;margin:auto;padding:32px}img{width:100%;height:auto}a{color:#006c89}section{border-top:1px solid #ccd9e1;margin-top:35px;break-inside:avoid}h1{font-size:30px}h2{font-size:21px}nav{line-height:1.9}</style><h1>NYC pickup site analysis</h1><p>Frozen December 13, 2026. All distance changes compare the alternative with Model A at the same facility count.</p><nav>']
    gallery+=[' · '.join(f'<a href="#{key}">{title}</a>' for key,title in names.items())+'</nav>']
    for key,title in names.items():
        assert all((F/(key+ext)).is_file() for ext in ['.png','.svg'])
        gallery.append(f'<section id="{key}"><h2>{title}</h2><a href="figures/{key}.svg">Vector version</a><img src="figures/{key}.png" alt="{title}"></section>')
    (DEST/'figure_gallery.html').write_text('\n'.join(gallery)+'</html>',encoding='utf-8')
    audit=[]
    for folder in [OLD/'tables',OLD/'figures',OLD/'maps',PAPER,SOURCE/'tables',SOURCE/'figures']:
        for file in sorted(folder.iterdir()):
            if file.suffix not in ['.csv','.png','.svg']:
                continue
            target=(T if file.suffix=='.csv' else F)/file.name
            assert target.exists(),file
            status='Rebuilt from final results'
            if sha(file)==sha(target):
                status='Verified final source' if SOURCE in file.parents else 'Unaffected by 80-site revision'
            if file.stem in ['multistart_histogram','p90_table','p20_decile10_table']:
                status='Re-rendered from final data'
            audit.append([file.as_posix(),target.relative_to(DEST).as_posix(),status])
    for src,target,note in [
        ('Paper Figure 1 and slide 5','figures/figure1_accessibility_vs_p.png','Rebuilt curve and marginal gains'),
        ('Paper Table 3 and slide 6','figures/table3_paired_comparison.png','Rebuilt means, differences and replacement counts'),
        ('Slide 17','tables/worst_served_tracts_all_runs.csv','Maximum verified unchanged at displayed precision'),
        ('Historical paper tables and presentation notes','START_HERE.md','Replacement guide for historical prose and embedded items'),
        ('Original model and attempt manifests','tables/multistart_summary.csv','Superseded for final search reporting. Original technical attempts retained separately.'),
        ('Original 80-site run folders','tables/tract_assignments.csv','Assignments rebuilt by final analysis and verified against the matrix'),
        ('Original results summary','FINAL_ANALYSIS_SUMMARY.md','Final results only'),
        ('Original figure gallery','figure_gallery.html','Generated from snapshot'),
        ('New consolidated 80-site histogram','figures/p80_robustness_histogram.png','All four models on shared scales'),
        ('New combined table','figures/combined_mean_p90.png','Means and P90 by group and model')]:
        assert (DEST/target).exists()
        audit.append([src,target,note])
    pd.DataFrame(audit,columns=['source','final_file','disposition']).to_csv(Q/'artifact_audit.csv',index=False)


def seal():
    import xml.etree.ElementTree as ET
    from PIL import Image
    assert not (DEST/'SHA256SUMS.txt').exists()
    count=verify_source()
    labels={}
    for path in F.glob('*.svg'):
        labels[path.stem]=' '.join(''.join(x.itertext()) for x in ET.parse(path).iter() if x.tag.endswith('}text'))
        with Image.open(path.with_suffix('.png')) as im:
            im.verify()
    assert len(labels)==12
    for name in ['combined_mean_p90','table3_paired_comparison','figure4_efficiency_equity_across_p']:
        assert '−44.8' in labels[name] and '+2.4' in labels[name]
    assert '11 of 80' in labels['table3_paired_comparison']
    assert '1,769.3' in labels['combined_mean_p90'] and '1,782.5' in labels['p90_table']
    assert '9.77' in labels['figure1_accessibility_vs_p']
    for m in [3,6,2,4]:
        assert f'{m} starts found the best set' in labels['p80_robustness_histogram']
    text=' '.join(labels.values())
    for path in DEST.glob('*.md'):
        body=path.read_text(encoding='utf-8')
        assert all((DEST/link).exists() for link in re.findall(r'\]\(([^)]+)\)',body))
        text+=' '+body
    text+=' '+(T/'table3_paired_comparison_rounded.csv').read_text(encoding='utf-8-sig')
    assert not re.search(r'(?<![\d.,])(?:34\.5|34\.47|942\.6|908\.1|1,029\.3|1,031\.4|5 of 80)(?!\d)',text)
    bins=read(T/'p80_histogram_bins.csv')
    assert (bins.groupby('model').starts.sum()==1000).all() and bins.starts.max()<=450
    for p in COUNTS:
        df=read(T/f'tract_changes_p{p:03}.csv')
        assert len(df)==2226 and np.allclose(df.distance_B_m-df.distance_A_m,df.delta_B_minus_A_m)
        if p!=80:
            old=read(OLD/'tables'/f'tract_changes_p{p:03}.csv')
            assert np.array_equal(df.GEOID,old.GEOID) and np.allclose(old.delta_B_minus_A_m,df.delta_B_minus_A_m)
    assert len(read(T/'facility_overlap_and_changes.csv').query('p==80 and selection=="SHARED"'))==69
    assert len(read(T/'table5_selected_candidate_facilities.csv').query('p==80'))==320
    row=read(T/'table3_paired_A_B_comparison.csv').iloc[-1]
    assert round(row.high_svi_mean_change_m,1)==-44.8 and row.A_only==11
    for path in (SOURCE/'tables').glob('*.csv'):
        assert sha(path)==sha(T/path.name)
    for path in sorted((SOURCE/'starts').glob('*')):
        assert sha(path)==sha(DEST/'starts'/path.name)
    write({'date':'2026-12-13','status':'FROZEN','new_experiments':0,
           'protected_input_checks':count,'verified_assignments':26712,'p80_starts':4000,
           'p80_shared_A_linear':69,'p80_linear_minus_A_high_SVI_m':row.high_svi_mean_change_m,
           'historical_table_names_accounted_for':len(list((OLD/'tables').glob('*.csv'))),
           'figure_pairs':len(labels),'tables':len(list(T.glob('*.csv'))),
           'source_checksums':sha(SOURCE/'checksums.json'),'report_script_sha256':sha(__file__),
           'checks':'PASS'},Q/'freeze.json')
    inventory={p.relative_to(DEST).as_posix():sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
    (DEST/'SHA256SUMS.txt').write_text(''.join(f'{h}  {name}\n' for name,h in inventory.items()),encoding='utf-8')
    archive=DEST.with_suffix('.zip')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(DEST.rglob('*')):
            if p.is_file():
                z.write(p,p.relative_to(DEST).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert set(z.namelist())==set(inventory)|{'SHA256SUMS.txt'}
        for name,h in inventory.items():
            assert hashlib.sha256(z.read(name)).hexdigest()==h
    archive.with_suffix('.zip.sha256').write_text(f'{sha(archive)}  {archive.name}\n',encoding='utf-8')
    print('Frozen',len(inventory),'files',archive.stat().st_size,sha(archive))

if __name__=='__main__':
    if sys.argv[1:]==['--seal']:
        seal()
    elif not sys.argv[1:]:
        build()
        handoff()
    else:
        raise SystemExit('Use no arguments to prepare, or --seal after review.')
