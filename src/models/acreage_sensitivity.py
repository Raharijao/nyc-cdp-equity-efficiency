import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
from pathlib import Path
import hashlib, json, time, sys, platform
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pmedian import descent, greedy_add, reconstruct, metrics

BASE = Path('outputs/approved_midterm_matrix_2026-10-25')
OLD = Path('outputs/modeling_2026-10-28')
OUT = Path('outputs/acreage_sensitivity_2026-11-22')

def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')

def main():
    if OUT.exists():
        raise FileExistsError('Preserve completed or partial results; choose a new output version.')
    OUT.mkdir(parents=True)
    for folder in ['tables', 'runs', 'figures', 'evidence']:
        (OUT / folder).mkdir()
    cfg = json.loads(Path('docs/modeling/experiment_config.json').read_text())
    protected = pd.read_csv('outputs/midterm_integration_2026-10-25/tables/protected_inputs_verified_after.csv')
    before = {p.as_posix(): sha(p) for root in [BASE, OLD] for p in root.rglob('*') if p.is_file()}
    for r in protected.itertuples():
        assert sha(r.path) == r.sha256, r.path
        before[r.path] = r.sha256
    dump(OUT / 'evidence/input_checksums.json', before)
    assert sha(BASE / 'preliminary_walking_distance_m.npz') == cfg['matrix_sha256']
    with np.load(BASE / 'preliminary_walking_distance_m.npz', allow_pickle=False) as z:
        full, geo, all_ids = z['distance_m'], z['GEOID'], z['GISPROPNUM']
    t = pd.read_csv(BASE / 'tables/tract_index.csv', dtype={'GEOID': str})
    c = pd.read_csv(BASE / 'tables/candidate_property_index.csv')
    assert np.array_equal(t.GEOID, geo) and np.array_equal(c.park_property_id, all_ids)
    keep = c.acres_reported.ge(2).to_numpy()
    D = np.ascontiguousarray(full[:, keep])
    ids = all_ids[keep]
    P, S = t.E_TOTPOP.to_numpy(), t.RPL_THEMES.to_numpy()
    assert D.shape == (2226, 298) and P.sum() == 8594727
    assert np.isfinite(D).any(axis=1).all() and not np.isnan(D).any()
    assert np.array_equal(keep, c['eligible_acres_2'].to_numpy())
    patterns, inv = np.unique(np.isfinite(D), axis=0, return_inverse=True)
    groups = [np.where(row)[0] for row in patterns]
    assert len(groups) == 2 and not set(groups[0]) & set(groups[1])
    c['retained_at_two_acres'] = keep
    c.to_csv(OUT / 'tables/candidate_screen.csv', index=False)
    c.loc[keep].to_csv(OUT / 'tables/candidate_index.csv', index=False)
    t.to_csv(OUT / 'tables/tract_index.csv', index=False)
    config = dict(date='2026-11-22', p=20, alpha=[0, 1], restarts=12,
                  seed=cfg['seed'], max_swaps=cfg['max_swaps'], minimum_total_property_acres=2,
                  baseline_minimum_total_property_acres=1, matrix_sha256=cfg['matrix_sha256'],
                  source_matrix=str(BASE / 'preliminary_walking_distance_m.npz'),
                  candidate_column_rule='acres_reported >= 2 on the existing validated 431-property universe',
                  baseline_results_reused=True, other_eligibility_rules_unchanged=True,
                  initialization='Same baseline seed formula; A greedy first start, B warm-starts from A; alternating greedy/random thereafter.',
                  authorization='User requested one-acre versus two-acre comparison at p=20, Models A and B.',
                  python=sys.version, platform=platform.platform(), global_optimality_certified=False)
    dump(OUT / 'configuration.json', config)
    all_results, selections, distances, checks = {}, {}, {}, []
    for alpha in [0, 1]:
        model = 'A' if alpha == 0 else 'B'
        old = json.loads((OLD / f'runs/p020_alpha{alpha}/result.json').read_text())
        selected = np.array([np.where(all_ids == pid)[0][0] for pid in old['selected_ids']])
        _, dd = reconstruct(full, selected)
        assert np.isfinite(dd).all()
        assert np.isclose(metrics(dd, P, S, cfg['distance_bands_m'])['mean_m'], old['mean_m'])
        all_results[(1, model)], selections[(1, model)], distances[(1, model)] = old, old['selected_ids'], dd
        w = P * (1 + alpha * S)
        log, best = [], None
        folder = OUT / f'runs/model_{model}'
        folder.mkdir()
        for restart in range(12):
            seed = cfg['seed'] + 20 * 1000 + int(alpha * 100) * 10 + restart
            rng = np.random.default_rng(seed)
            if restart == 0 and alpha == 1:
                initial = np.array([np.where(ids == pid)[0][0] for pid in selections[(2, 'A')]])
            elif restart == 0:
                initial = np.array([js[np.argmin(w[inv == g] @ D[np.ix_(inv == g, js)])] for g, js in enumerate(groups)])
                initial = greedy_add(D, w, initial, 20)
            else:
                initial = np.array([rng.choice(js) for js in groups])
                if restart % 2:
                    initial = greedy_add(D, w, initial, 20)
                else:
                    initial = np.sort(np.r_[initial, rng.choice(np.setdiff1d(np.arange(len(ids)), initial), 20-len(initial), replace=False)])
            tick = time.monotonic()
            sel, obj, swaps, delta, converged = descent(D, w, initial, cfg['max_swaps'])
            assigned, dd = reconstruct(D, sel)
            assert converged and len(set(sel)) == 20 and np.isfinite(dd).all()
            assert np.isclose(obj, sum(float(w[i])*float(dd[i]) for i in range(len(P))), rtol=1e-12)
            log.append(dict(restart=restart, seed=seed, objective_person_m=float(obj), swaps=int(swaps),
                            seconds=time.monotonic()-tick, selected_ids=';'.join(ids[sel]), local_optimum=bool(converged)))
            if best is None or obj < best[1]:
                best = (sel.copy(), float(obj))
        sel, obj = best
        assigned, dd = reconstruct(D, sel)
        # Independently enumerate all replacements, without the search's swap implementation.
        remaining = np.setdiff1d(np.arange(len(ids)), sel)
        best_delta = 0.
        for old_site in sel:
            without = D[:, sel[sel != old_site]].min(axis=1)
            costs = np.sum(w[:, None] * np.minimum(D[:, remaining], without[:, None]), axis=0)
            best_delta = min(best_delta, float(costs.min()-obj))
        assert best_delta >= -max(.01, obj*1e-10)
        manual = np.array([min((D[i, j], j) for j in sel)[1] for i in range(len(P))])
        assert np.array_equal(manual, assigned)
        m = metrics(dd, P, S, cfg['distance_bands_m'])
        assert np.isclose(m['mean_m'], sum(P*dd)/sum(P))
        assert np.isclose(m['high_svi_mean_m'], sum(P[S >= .75]*dd[S >= .75])/sum(P[S >= .75]))
        result = dict(model=model, alpha=alpha, p=20, candidates=len(ids), restarts=12,
                      objective_person_m=obj, selected_ids=ids[sel].tolist(),
                      status='VALIDATED_ONE_SWAP_LOCAL_OPTIMUM', globally_optimal=False, **m)
        all_results[(2, model)], selections[(2, model)], distances[(2, model)] = result, ids[sel].tolist(), dd
        pd.DataFrame(log).to_csv(folder / 'restart_log.csv', index=False)
        a = t[['GEOID','borough','E_TOTPOP','RPL_THEMES']].copy()
        a['candidate_id'], a['distance_m'] = ids[assigned], dd
        a.to_csv(folder / 'tract_assignments.csv', index=False)
        c.set_index('park_property_id').loc[ids[sel]].reset_index().to_csv(folder / 'selected_facilities.csv', index=False)
        dump(folder / 'result.json', result)
        checks.append(dict(model=model, status='PASS', tracts_served=2226, selected=20,
                           nonfinite_assignments=0, full_swap_neighbors_checked=20*len(remaining),
                           best_remaining_swap_delta_person_m=best_delta))
        print('MODEL', model, json.dumps(m), flush=True)
    assert all_results[(2, 'B')]['objective_person_m'] <= float((P*(1+S))@distances[(2, 'A')]) + .01
    rows, changes, overlaps = [], [], []
    for acres in [1, 2]:
        for model in ['A', 'B']:
            r = all_results[(acres, model)]
            rows.append(dict(minimum_acres=acres, model=model, candidates=431 if acres==1 else 298,
                             **metrics(distances[(acres, model)], P, S, cfg['distance_bands_m'])))
        delta = distances[(acres, 'B')] - distances[(acres, 'A')]
        ch = t[['GEOID','borough','E_TOTPOP','RPL_THEMES']].copy()
        ch['minimum_acres'], ch['B_minus_A_m'] = acres, delta
        changes.append(ch)
        ar, br = all_results[(acres, 'A')], all_results[(acres, 'B')]
        overlaps.append(dict(minimum_acres=acres, shared_sites=len(set(selections[(acres,'A')]) & set(selections[(acres,'B')])),
                             overall_B_minus_A_m=br['mean_m']-ar['mean_m'],
                             high_SVI_B_minus_A_m=br['high_svi_mean_m']-ar['high_svi_mean_m'],
                             shorter_population_pct=100*P[delta < -1e-6].sum()/P.sum(),
                             longer_population_pct=100*P[delta > 1e-6].sum()/P.sum(),
                             unchanged_population_pct=100*P[np.abs(delta)<=1e-6].sum()/P.sum()))
    pd.DataFrame(rows).to_csv(OUT / 'tables/accessibility_comparison.csv', index=False)
    pd.DataFrame(overlaps).to_csv(OUT / 'tables/paired_A_B_comparison.csv', index=False)
    pd.concat(changes).to_csv(OUT / 'tables/tract_A_B_changes.csv', index=False)
    site_changes = []
    for model in ['A', 'B']:
        for pid in sorted(set(selections[(1,model)]) | set(selections[(2,model)])):
            row = c.set_index('park_property_id').loc[pid]
            site_changes.append(dict(model=model, park_property_id=pid, name=row.display_name,
                                     borough=row.borough, acres=row.acres_reported,
                                     selected_one_acre=pid in selections[(1,model)],
                                     selected_two_acres=pid in selections[(2,model)]))
    pd.DataFrame(site_changes).to_csv(OUT / 'tables/site_changes.csv', index=False)
    pd.DataFrame(checks).to_csv(OUT / 'tables/independent_validation.csv', index=False)
    for model in ['A','B']:
        ch = t[['GEOID','borough','E_TOTPOP','RPL_THEMES']].copy()
        ch['two_minus_one_acre_m'] = distances[(2,model)]-distances[(1,model)]
        ch.to_csv(OUT / f'tables/threshold_changes_model_{model}.csv', index=False)
    # Map markers show one validated proxy per property; routing uses every approved proxy.
    gpkg = BASE / 'final_midterm_universe_PROVISIONAL.gpkg'
    tracts = gpd.read_file(gpkg, layer='all_tracts_with_cohort_flags')
    proxies = gpd.read_file(gpkg, layer='validated_access_proxies')
    points = proxies.sort_values('proxy_id').drop_duplicates('park_property_id').set_index('park_property_id')
    fig, axes = plt.subplots(1, 2, figsize=(13, 7))
    for ax, model in zip(axes, ['A','B']):
        tracts.plot(ax=ax, facecolor='#f2f3f5', edgecolor='#d8dde2', linewidth=.15)
        one, two = set(selections[(1,model)]), set(selections[(2,model)])
        for sites, color, marker in [(one & two,'#778899','o'),(one-two,'#c45b35','X'),(two-one,'#007f7a','^')]:
            if sites:
                points.loc[sorted(sites)].plot(ax=ax, color=color, marker=marker, markersize=52)
        ax.set_title(f'Model {model}: 20 hypothetical CDPs')
        ax.set_axis_off()
    fig.legend(handles=[Line2D([],[],color=color,marker=marker,linestyle='',label=label) for color,marker,label in
                        [('#778899','o','Selected under both thresholds'),('#c45b35','X','One-acre scenario only'),('#007f7a','^','Two-acre scenario only')]],
               loc='lower center', ncol=3)
    fig.suptitle('Total-property acreage sensitivity | same 2,226 tracts and walking network')
    fig.text(.5,.055,'EPSG:32618 | Research candidates; not official CDPs. Proxy markers are not verified entrances.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.09,1,.96))
    fig.savefig(OUT / 'figures/selected_site_changes.png', dpi=180)
    plt.close(fig)
    for path, expected in before.items():
        assert sha(path) == expected, path
    qa = dict(status='PASS', modeled_tracts=2226, population=int(P.sum()), candidates=298,
              finite_pairs=int(np.isfinite(D).sum()), nonfinite_pairs=int(np.isinf(D).sum()),
              nonfinite_assignments=0, protected_and_baseline_files_unchanged=len(before),
              baseline_preserved=True, common_AB_universe=True, artificial_connections_added=False,
              source_graph_changed=False, globally_optimal=False)
    dump(OUT / 'qa_summary.json', qa)
    report = ['# Two-acre candidate sensitivity — November 22, 2026', '',
              'Separate p=20 sensitivity using the existing population, SVI, primary routing policy, validated proxies and distance matrix. Only the minimum total-property acreage changes. Baseline results are reused; new A/B runs use the same 12-start algorithm, seed formula and initialization policy.', '',
              'All 2,226 tracts / 8,594,727 residents remain included. Candidates decrease from 431 to 298. Both new solutions passed independent assignment, objective and exhaustive single-swap checks. These remain local optima, without a global optimality certificate.', '',
              '| Minimum acres | Model | Overall mean m | High-SVI mean m | Population within 2 km % | High-SVI within 2 km % |',
              '|---|---|---|---|---|---|']
    for r in rows:
        report.append(f"| {r['minimum_acres']} | {r['model']} | {r['mean_m']:.2f} | {r['high_svi_mean_m']:.2f} | {r['population_within_2000m_pct']:.2f} | {r['high_svi_population_within_2000m_pct']:.2f} |")
    for r in overlaps:
        report.append(f"\nAt {r['minimum_acres']} acre(s), B minus A is {r['overall_B_minus_A_m']:+.2f} m overall and {r['high_SVI_B_minus_A_m']:+.2f} m for high-SVI residents; {r['shared_sites']} of 20 sites are shared. Shorter / longer / unchanged population shares: {r['shorter_population_pct']:.2f}% / {r['longer_population_pct']:.2f}% / {r['unchanged_population_pct']:.2f}%.")
    report += ['', '## Site changes']
    for model in ['A','B']:
        for label, values in [('Removed',set(selections[(1,model)])-set(selections[(2,model)])),('Added',set(selections[(2,model)])-set(selections[(1,model)]))]:
            report.append(f"- Model {model}, {label.lower()}: " + ', '.join(f"{pid} ({c.set_index('park_property_id').loc[pid,'display_name']})" for pid in sorted(values)))
    report += ['', '## Interpretation and limits',
               'This tests one stricter screening assumption at one facility count. It does not establish an appropriate operational acreage or usable site capacity. Search uncertainty remains, and results do not validate the omitted no-proxy properties or excluded tracts. All original eligibility, access restrictions, origin assignments and cohort exclusions remain unchanged.',
               '', 'Reproduce from repository root with: python src/models/acreage_sensitivity.py. The script refuses to overwrite its output directory. Results include per-tract assignments and changes, site selections, restart logs, configuration, checksums, independent QA and the comparison map. No commit or push.']
    (OUT / 'implementation_report.md').write_text('\n'.join(report)+'\n', encoding='utf-8')
    dump(OUT / 'checksums.json', {p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file()})
    print(json.dumps({'qa':qa, 'comparison':overlaps}), flush=True)

if __name__ == '__main__':
    main()
