from pathlib import Path
import json
import platform
import time
import math
import statistics
import final_search as fs
import pandas as pd
import numpy as np
import numba
import matplotlib
from pmedian import reconstruct, weighted_quantile, metrics

OUT = fs.OUT
TABLES = OUT / 'tables'
QA = OUT / 'qa'
EPS = fs.CFG['equal_distance_tolerance_m']
LABELS = {0: 'Model A', 1: 'Linear B', 3: 'SVI³', 5: 'SVI⁵'}


def read_starts(p, k, n):
    df = pd.read_csv(OUT / 'starts' / f'p{p:03}_{fs.MODELS[k]}.csv', float_precision='round_trip')
    assert len(df) == n and np.array_equal(df.start_index, np.arange(n))
    assert (df.p == p).all() and (df.exponent == k).all() and df.converged.all()
    assert df.seed.nunique() == n and (df.runtime_s >= df.descent_s).all()
    assert (df.descent_s > 0).all() and np.isfinite(df.objective).all()
    lookup = dict(zip(fs.ids, range(len(fs.ids))))
    w = fs.weights(k)
    for sites, part in df.groupby('selected_ids'):
        sel = np.array([lookup[v] for v in sites.split(';')])
        assert len(sel) == p and (np.diff(sel) > 0).all()
        d = fs.D[:, sel].min(axis=1)
        assert np.isfinite(d).all() and np.allclose(part.objective, w @ d, rtol=1e-12)
    i = df.objective.idxmin()
    best = df.loc[i]
    same = np.isclose(df.objective, best.objective, rtol=1e-12, atol=1e-4)
    sets = df.selected_ids == best.selected_ids
    info = dict(p=p, model=fs.MODELS[k], starts=n, distinct_initial_sets=df.initial_ids.nunique(),
                best=best.objective, median=df.objective.median(), mean=statistics.mean(df.objective),
                worst=df.objective.max(), spread=df.objective.max()-best.objective,
                spread_pct=100*(df.objective.max()/best.objective-1),
                unique_final_sets=df.selected_ids.nunique(), best_objective_hits=int(same.sum()),
                best_objective_pct=100*same.mean(), best_set_hits=int(sets.sum()), best_set_pct=100*sets.mean(),
                first_best_index=int(i), best_set=best.selected_ids,
                mean_runtime_s=df.runtime_s.mean(), total_worker_s=df.runtime_s.sum(),
                midterm_status='new specification')
    if k in [0, 1]:
        fs.replay(df, p, k)
        prior = json.loads((fs.old_run(p, k) / 'result.json').read_text())
        prev = prior['objective_person_m']
        old_set = set(prior['selected_ids'])
        hits = (df.selected_ids == ';'.join(sorted(old_set)))
        assert hits.iloc[:12].any() and best.objective <= prev + 0.001
        new_set = set(best.selected_ids.split(';'))
        status = 'improved' if prev-best.objective > max(.0001,prev*1e-12) else 'reproduced'
        info.update(midterm_status=status, midterm_objective=prev, midterm_set_hits=int(hits.sum()),
                    improvement=prev-best.objective, improvement_pct=100*(prev-best.objective)/prev,
                    original_set_retained=new_set == old_set, midterm_removed=';'.join(sorted(old_set-new_set)),
                    final_added=';'.join(sorted(new_set-old_set)))
    return info, np.array([lookup[v] for v in best.selected_ids.split(';')])


def share_changes(d, base, pop):
    change = d-base
    out = {}
    for name, mask in [('shorter', change < -EPS), ('longer', change > EPS), ('unchanged', abs(change) <= EPS)]:
        out[name+'_population'] = int(pop[mask].sum())
        out[name+'_pct'] = 100*pop[mask].sum()/pop.sum()
    assert sum(out[key+'_population'] for key in ['shorter','longer','unchanged']) == pop.sum()
    return out


def check_quantile(d, pop, value, q):
    # Check the first cumulative crossing directly, including ties.
    assert pop[d < value].sum() < q*pop.sum() <= pop[d <= value].sum()


def validate(p, k, sel, a, d, obj):
    D, w = fs.D, fs.weights(k)
    manual = np.array([min(sel, key=lambda j: (row[j], j)) for row in D])
    assert np.array_equal(a, manual) and np.isfinite(d).all()
    objective = math.fsum(w*d)
    assert math.isclose(objective, obj, rel_tol=1e-12)
    others = np.setdiff1d(np.arange(len(fs.ids)), sel)
    candidates = D[:, others]
    best = np.inf
    for j in sel:
        keep = D[:, sel[sel != j]].min(axis=1)
        trials = np.minimum(candidates, keep[:, None])
        best = min(best, (w @ trials).min())
    assert best >= objective - max(.0001,objective*1e-12)
    return dict(p=p, model=fs.MODELS[k], served=len(d), selected=len(sel),
                checked_swaps=p*len(others), nearest_and_ties='PASS',
                recomputed_objective=objective, best_neighbor_minus_saved=best-objective,
                one_swap_QA='PASS', global_optimality_certified=False)


def main():
    fs.load()
    cfg = json.loads((OUT / 'search_config.json').read_text())
    assert cfg['script_sha256'] == fs.sha(fs.__file__)
    P, S = fs.P, fs.S
    # Equal-count tract quantiles, with tied scores kept together.
    dec, edges = pd.qcut(S, 10, labels=False, retbins=True)
    dec += 1
    high, top = S >= .75, dec == 10
    assert high.sum() == 963 and P[high].sum() == 4101777
    assert top.sum() == 223 and P[top].sum() == 1108074
    assert np.all((np.bincount(dec)[1:] >= 222) & (np.bincount(dec)[1:] <= 223))
    tract = fs.t[['GEOID','borough','E_TOTPOP','RPL_THEMES']].copy()
    tract['decile'], tract['high_svi'] = dec, high
    tract.to_csv(TABLES / 'tract_deciles.csv', index=False)
    summaries, runs, by_decile, tails, selected, changes, checks, assignments, comparisons = ([] for _ in range(9))
    for p in sorted(fs.COUNTS):
        bests, sets = {}, {}
        for k, model in fs.MODELS.items():
            info, sel = read_starts(p, k, cfg['starts'])
            summaries.append(info)
            a,d = reconstruct(fs.D, sel)
            bests[k], sets[k] = d, set(fs.ids[sel])
            base = bests[0]
            checks.append(validate(p, k, sel, a, d, info['best']))
            row = dict(p=p, model=model)
            tr = pd.DataFrame({'GEOID':fs.geo, **row, 'assigned_site':fs.ids[a],
                               'distance_m':d, 'change_vs_A_m':d-base})
            assignments.append(tr)
            sites = fs.c.iloc[sel][['park_property_id','display_name','borough','acres_reported']].copy()
            sites['p'], sites['model'] = p, model
            sites['in_A'] = sites.park_property_id.isin(sets[0])
            selected.append(sites)
            both = sets[k] & sets[0]
            for site in sorted(sets[k] ^ sets[0]):
                park = fs.c[fs.c.park_property_id == site].iloc[0]
                changes.append(dict(**row, change='added' if site in sets[k] else 'removed',
                                    park_property_id=site, name=park.display_name, borough=park.borough))
            m = metrics(d, P, S, fs.CFG['distance_bands_m'])
            check_quantile(d,P,m['median_population_weighted_m'],.5)
            result = dict(**row, objective=info['best'], mean_m=m['mean_m'],
                          median_m=m['median_population_weighted_m'], p90_m=m['p90_population_weighted_m'],
                          high_svi_mean_m=m['high_svi_mean_m'], shared_with_A=len(both),
                          replaced_vs_A=p-len(both), **share_changes(d,base,P))
            tail = dict(**row)
            for label, mask in [('overall',np.ones(len(P),bool)),('high_svi',high),('decile10',top)]:
                u, b, pop = d[mask],base[mask],P[mask]
                value = weighted_quantile(u,pop,.9)
                check_quantile(u,pop,value,.9)
                tail[label+'_p90_m'] = value
                tail[label+'_p90_change_m'] = value-weighted_quantile(b,pop,.9)
                result[label+'_mean_change_m'] = np.average(u-b,weights=pop)
                result[label+'_mean_m'] = np.average(u,weights=pop)
                assert math.isclose(math.fsum(pop*u)/pop.sum(),result[label+'_mean_m'],rel_tol=1e-12)
            result.pop('overall_mean_m')
            assert abs(tail['overall_p90_m']-result['p90_m']) < EPS
            x,y = tail['overall_p90_change_m'],tail['decile10_p90_change_m']
            tail['opposite_directions'] = bool((x > EPS and y < -EPS) or (x < -EPS and y > EPS))
            tails.append(tail)
            runs.append(result)
            if p == 20:
                for j in range(1, 11):
                    mask = dec == j
                    pop, u = P[mask], d[mask]
                    q = weighted_quantile(u,pop,.9)
                    check_quantile(u,pop,q,.9)
                    by_decile.append(dict(**row, decile=j, tracts=int(mask.sum()), population=int(pop.sum()),
                         min_SVI=S[mask].min(), max_SVI=S[mask].max(),
                         mean_m=np.average(u,weights=pop), p90_m=q,
                         mean_change_m=np.average(u-base[mask],weights=pop),
                         p90_change_m=q-weighted_quantile(base[mask],pop,.9),
                         **share_changes(u,base[mask],pop)))
        for k in fs.MODELS:
            w = fs.weights(k)
            for other in fs.MODELS:
                comparisons.append(dict(p=p, objective_model=fs.MODELS[k], evaluated_set=fs.MODELS[other],
                                        other_minus_own=float(w @ (bests[other]-bests[k]))))
    df = pd.DataFrame(by_decile)
    for name, group in df.groupby('model'):
        row = next(r for r in runs if r['p']==20 and r['model']==name)
        assert group.population.sum()==P.sum() and group.tracts.sum()==len(P)
        assert abs(np.average(group.mean_change_m,weights=group.population)-row['overall_mean_change_m'])<EPS
    for name, data in [('multistart_summary',summaries),('model_comparison',runs),
                       ('p20_svi_deciles',by_decile),('p90_comparison',tails),
                       ('selected_sites',pd.concat(selected)),('site_changes_vs_A',changes),
                       ('tract_assignments',pd.concat(assignments)),('p20_decile10',df[df.decile==10])]:
        pd.DataFrame(data).to_csv(TABLES / f'{name}.csv',index=False)
    revisions = []
    for r in summaries:
        if r['midterm_status'] != 'improved':
            continue
        for field, direction in [('midterm_removed','removed'),('final_added','added')]:
            for pid in r[field].split(';'):
                park = fs.c.loc[fs.c.park_property_id.eq(pid)].iloc[0]
                revisions.append(dict(p=r['p'], model=r['model'], change=direction, park_property_id=pid,
                                      name=park.display_name, borough=park.borough))
    pd.DataFrame(revisions).to_csv(TABLES / 'site_changes_vs_midterm.csv', index=False)
    pd.DataFrame(checks).to_csv(QA / 'solution_validation.csv', index=False)
    pd.DataFrame(comparisons).to_csv(QA / 'cross_objectives.csv', index=False)
    protected = json.loads((QA / 'input_checksums.json').read_text())
    for path,h in protected.items():
        assert fs.sha(path) == h, path
    fs.save_json(QA / 'validation.json', dict(status='PASS', files_unchanged=len(protected),
                 midterm_starts_replayed=72, specifications=len(checks), total_starts=len(checks)*cfg['starts'],
                 total_exhaustive_swaps_checked=sum(x['checked_swaps'] for x in checks),
                 starts_objectives_checked=True, decile_edges=edges.tolist(), decile_reconciliation='PASS',
                 quantile_checks='PASS', unreachable_assignments=0, population=int(P.sum()), tracts=len(P),
                 highest_decile_population=int(P[top].sum()), high_svi_population=int(P[high].sum()),
                 python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                 numba=numba.__version__, matplotlib=matplotlib.__version__))
    print(pd.DataFrame(summaries)[['p','model','best_set_hits','midterm_status','improvement_pct']])
    print('Cross-objective warnings', [r for r in comparisons if r['other_minus_own'] < -.01])
    print('Checks passed',flush=True)


if __name__ == '__main__':
    main()
