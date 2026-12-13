import final_search as fs
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

OUT = fs.OUT
T = OUT / 'tables'
F = OUT / 'figures'
INK, MUTED, RULE = '#102E44', '#455E70', '#CCD9E1'
COLORS = {'A':'#466580','Linear':'#006C89','Cubic':'#CC5A1D','Quintic':'#624396'}
NAMES = {'A':'Model A','Linear':'Linear B','Cubic':'SVI³','Quintic':'SVI⁵'}
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.labelcolor':INK,
                     'xtick.color':MUTED,'ytick.color':MUTED,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':RULE,
                     'svg.fonttype':'none','axes.unicode_minus':True})


def save(fig, name):
    fig.savefig(F / (name+'.png'), dpi=220, facecolor='white')
    fig.savefig(F / (name+'.svg'), facecolor='white')
    plt.close(fig)


def histogram():
    fig, axes = plt.subplots(3,4,figsize=(15,10))
    fig.subplots_adjust(left=.079,right=.975,bottom=.138,top=.81,hspace=.59,wspace=.31)
    fig.text(.034,.944,'How often did the search find the best site set?',fontsize=22,weight='bold')
    fig.text(.034,.902,'Each panel shows 1,000 final objectives. Lower values are better within a panel. Each model uses its own weights and horizontal scale.',fontsize=11)
    for i,p in enumerate([5,20,80]):
        for j,model in enumerate(NAMES):
            ax = axes[i,j]
            data = pd.read_csv(OUT / 'starts' / f'p{p:03}_{model}.csv',float_precision='round_trip')
            x = data.objective.to_numpy()/1e9
            winner = data.iloc[x.argmin()].selected_ids
            hits = (data.selected_ids == winner).sum()
            if i == 0:
                ax.set_title(NAMES[model],fontsize=14,color=COLORS[model],weight='bold',pad=19)
            if j == 0:
                ax.set_ylabel(f'{p} sites\nStarts',fontsize=11,labelpad=9,weight='bold')
            if np.ptp(x) < 1e-10:
                ax.bar([x[0]], [len(x)], width=.002, color=COLORS[model])
                ax.set_xlim(x[0]-.008,x[0]+.008)
                ax.set_xticks([x[0]],[f'{x[0]:.5f}'])
            else:
                ax.hist(x, bins=25, color=COLORS[model],rwidth=.89)
                ax.set_xticks([x.min(),(x.min()+x.max())/2,x.max()])
                ax.xaxis.set_major_formatter('{x:.4f}')
            ax.text(.98,.92,f'{hits:,} best-set hits',ha='right',va='top',fontsize=10,transform=ax.transAxes,
                    bbox=dict(facecolor='white',alpha=.92,edgecolor='none',pad=2))
            ax.set_axisbelow(True)
            ax.grid(axis='y',color=RULE,alpha=.68,linewidth=.6)
            ax.set_ylim(bottom=0,top=ax.get_ylim()[1]*1.18)
            ax.yaxis.set_major_locator(MaxNLocator(4,integer=True))
            ax.tick_params(length=0,labelsize=9,pad=5)
    fig.text(.52,.067,'Final objective (billions of weighted person-meters)',ha='center',fontsize=12,weight='bold')
    fig.text(.034,.024,'A hit means the identical best observed facility set. Within each five-site model all starts returned one set. Frequencies describe this mix of starting methods.',fontsize=10,color=MUTED)
    save(fig,'multistart_histogram')


def decile_plot(df):
    fig,ax = plt.subplots(figsize=(11.6,6.6))
    fig.subplots_adjust(left=.105,right=.956,top=.747,bottom=.204)
    fig.text(.045,.91,'Walking distance changes most in deciles 6 and 9',weight='bold',fontsize=20)
    fig.text(.045,.85,'Mean change from Model A at 20 sites, weighted by population. Negative values indicate shorter walks.',fontsize=11)
    handles = []
    for model,marker,size,lw,style in [('Linear','s',7,2,'-'),('Cubic','o',11,3.5,'-'),('Quintic','D',5,1.6,(0,(5,3)))]:
        vals = df[df.model==model].sort_values('decile')
        line, = ax.plot(vals.decile,vals.mean_change_m,marker=marker,markersize=size,
                       color=COLORS[model],markeredgecolor='white',markeredgewidth=.75,
                       linestyle=style,linewidth=lw,label=NAMES[model],zorder=4)
        handles.append(line)
    ax.axvspan(9.58,10.44,color='#E7F1F6')
    ax.axhline(0,color=INK,linewidth=1.1)
    ax.set_xticks(range(1,11))
    ax.set_xlim(.65,10.45)
    ax.set_ylim(-100,100)
    ax.grid(axis='y',color=RULE,linewidth=.7)
    ax.set_ylabel('Change in mean distance (m)',labelpad=9)
    ax.set_xlabel('Tract SVI decile, lowest to highest',labelpad=9)
    ax.tick_params(length=0,pad=6)
    ax.legend(handles=handles,ncol=3,frameon=False,loc='lower left',bbox_to_anchor=(0,1.002),borderaxespad=0)
    ax.text(10,91,'Top 10%',ha='center',va='top',fontsize=9,color=INK)
    fig.text(.045,.064,'The SVI³ and SVI⁵ series coincide in every decile. Each diamond sits inside a circle. Decile 10 includes 223 tracts and 1,108,074 residents.',fontsize=10,color=MUTED)
    save(fig,'p20_decile_changes')

def signed(x):
    return '0.0' if abs(x)<.05 else f'{x:+,.1f}'.replace('-', '−')


def paper_table(name, title, subtitle, heads, positions, rows, notes, group_size, height):
    fig = plt.figure(figsize=(11.5,height))
    ax = fig.add_axes([0,0,1,1])
    ax.set_axis_off()
    ax.set_xlim(0,11.5)
    ax.set_ylim(0,height)
    ax.text(.35,height-.49,title,fontsize=18,weight='bold')
    ax.text(.35,height-.84,subtitle,fontsize=10.5,color=MUTED)
    y = height-1.42
    ax.add_patch(Rectangle((.33,y),10.84,.40,facecolor=INK))
    for j,(x,h) in enumerate(zip(positions,heads)):
        ax.text(x,y+.2,h,fontsize=10.5,ha='left' if j<2 else 'right',va='center',color='white',weight='bold')
    step = .355
    for i,row in enumerate(rows):
        y -= step
        if i % group_size == 0:
            ax.add_patch(Rectangle((.33,y),10.84,step,facecolor='#E9F0F4'))
        for j,(x,txt) in enumerate(zip(positions,row)):
            ax.text(x,y+.5*step,txt,fontsize=11,ha='left' if j<2 else 'right',va='center',
                    weight='bold' if i % group_size==0 else 'normal')
        ax.hlines(y,.33,11.17,color=RULE,lw=.65)
    for j,note in enumerate(notes):
        ax.text(.35,y-.32-j*.245,note,fontsize=9.6,color=MUTED)
    save(fig,name)


def tables():
    df = pd.read_csv(T / 'p90_comparison.csv')
    rows = []
    for r in df.to_dict('records'):
        row = [str(r['p']) if r['model']=='A' else '',NAMES[r['model']]]
        for group in ['overall','high_svi','decile10']:
            value,delta = r[group+'_p90_m'],r[group+'_p90_change_m']
            row.append(f'{value:,.1f}' + (f'  ({signed(delta)})' if r['model']!='A' else ''))
        rows.append(row)
    paper_table('p90_table','P90 walking distance by facility count and vulnerability',
                'Population-weighted meters. Parentheses show the change from Model A at the same facility count.',
                ['Sites','Model','All residents','High SVI','Decile 10'],[.51,1.39,5.40,8.12,10.95],rows,
                ['P90 is the distance covering at least 90% of each group’s population. Negative changes mean shorter distances.',
                 'High SVI uses a New York State rank ≥ 0.75. Decile 10 comprises the highest-ranked tenth of modeled NYC tracts.',
                 'Changes use unrounded results. A value of 0.0 indicates no change to the displayed precision.'],4,6.76)
    d10 = pd.read_csv(T / 'p20_decile10.csv')
    rows = [[NAMES[r.model],f'{r.mean_m:,.1f}',signed(r.mean_change_m),f'{r.p90_m:,.1f}',signed(r.p90_change_m),
             f'{r.shorter_pct:.2f}%',f'{r.longer_pct:.2f}%'] for r in d10.itertuples()]
    for j in [2,4,5,6]:
        rows[0][j]='—'
    paper_table('p20_decile10_table','Walking access for the highest SVI decile at 20 sites',
                '223 tracts with 1,108,074 residents. Observed state SVI ranks range from 0.9536 to 1.0000.',
                ['Model','Mean (m)','Δ mean','P90 (m)','Δ P90','Shorter','Longer'],
                [.48,2.01,4.68,6.33,7.78,9.36,10.92],rows,
                ['Distances use population weights. Changes are in meters relative to Model A. P90 is the population-weighted 90th percentile.',
                 'Shorter and longer report population shares relative to A. The remaining share has unchanged distance.'],4,3.68)


if __name__ == '__main__':
    histogram()
    df = pd.read_csv(T / 'p20_svi_deciles.csv')
    assert np.allclose(df[df.model=='Cubic'].mean_change_m,df[df.model=='Quintic'].mean_change_m)
    decile_plot(df)
    tables()
