import os
for key in ['OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMBA_NUM_THREADS']:
    os.environ[key] = '1'

import argparse
import csv
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from pmedian import descent, greedy_add, reconstruct

BASE = Path('outputs/approved_midterm_matrix_2026-10-25')
OLD = Path('outputs/modeling_2026-10-28')
OUT = Path('outputs/final_analysis_2026-12-12')
CFG = json.loads((OLD / 'experiment_configuration.json').read_text())
MODELS = {0: 'A', 1: 'Linear', 3: 'Cubic', 5: 'Quintic'}
COUNTS = [20, 5, 80]


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def load():
    global D, ids, geo, t, c, P, S, groups, inv
    matrix = BASE / 'preliminary_walking_distance_m.npz'
    assert sha(matrix) == CFG['matrix_sha256']
    with np.load(matrix, allow_pickle=False) as z:
        D, ids, geo = np.ascontiguousarray(z['distance_m']), z['GISPROPNUM'], z['GEOID']
    t = pd.read_csv(BASE / 'tables/tract_index.csv', dtype={'GEOID': str})
    c = pd.read_csv(BASE / 'tables/candidate_property_index.csv')
    assert np.array_equal(geo, t.GEOID) and np.array_equal(ids, c.park_property_id)
    assert np.array_equal(ids, np.unique(ids)) and len(set(geo)) == 2226
    P, S = t.E_TOTPOP.to_numpy(), t.RPL_THEMES.to_numpy()
    assert P.sum() == 8594727 and (P > 0).all() and ((S >= 0) & (S <= 1)).all()
    assert D.shape == (2226, 431) and np.isfinite(D).sum() == 827895 and (D >= 0).all()
    masks, inv = np.unique(np.isfinite(D), axis=0, return_inverse=True)
    groups = [np.flatnonzero(mask) for mask in masks]
    assert len(groups) == 2 and (masks.sum(axis=0) == 1).all()


def weights(k):
    return P * (1 + (S ** k if k else 0.0))


def old_run(p, k):
    return OLD / 'runs' / f'p{p:03}_alpha{k}'


def run_batch(job):
    p, k, start, end = job
    w = weights(k)
    warm = json.loads((old_run(p, 0) / 'result.json').read_text())['selected_ids']
    rows = []
    for r in range(start, end):
        tick = time.perf_counter()
        seed = CFG['seed'] + 1000*p + 1000*int(k != 0) + r
        rng = np.random.default_rng(seed)
        # Reproduce the first 12 starts and share B's seed schedule across exponents.
        if r == 0 and k:
            init = np.flatnonzero(np.isin(ids, warm))
            method = 'midterm_A'
        elif r == 0:
            init = np.array([js[np.argmin(w[inv == g] @ D[np.ix_(inv == g, js)])]
                             for g, js in enumerate(groups)])
            init = greedy_add(D, w, init, p)
            method = 'greedy'
        else:
            init = np.array([rng.choice(js) for js in groups])
            if r % 2:
                init = greedy_add(D, w, init, p)
                method = 'random_then_greedy'
            else:
                pool = np.setdiff1d(np.arange(len(ids)), init)
                init = np.sort(np.r_[init, rng.choice(pool, p-len(init), replace=False)])
                method = 'random'
        search_start = time.perf_counter()
        sel, obj, swaps, delta, done = descent(D, w, init, CFG['max_swaps'])
        stop = time.perf_counter()
        _, d = reconstruct(D, sel)
        assert done and len(set(sel)) == p and np.isfinite(d).all()
        assert np.isclose(w @ d, obj, rtol=1e-12)
        rows.append(dict(p=p, model=MODELS[k], exponent=k, start_index=r, seed=seed,
                         method=method, objective=float(obj), swaps=int(swaps),
                         runtime_s=stop-tick, descent_s=stop-search_start,
                         initial_ids=';'.join(ids[init]), selected_ids=';'.join(ids[sel]),
                         remaining_swap_delta=float(delta), converged=bool(done)))
    return rows


def verify_inputs():
    expected = json.loads((OLD / 'evidence/input_checksums.json').read_text())
    expected.update({(OLD / f).as_posix(): h for f, h in json.loads((OLD / 'checksums.json').read_text()).items()})
    extra = pd.read_csv('outputs/midterm_integration_2026-10-25/tables/protected_inputs_verified_after.csv')
    expected.update(dict(zip(extra.path, extra.sha256)))
    for path, h in expected.items():
        assert sha(path) == h, path
    for path in [OLD / 'checksums.json', Path('src/models/pmedian.py'), Path('src/models/run_experiments.py')]:
        expected[path.as_posix()] = sha(path)
    save_json(OUT / 'qa/input_checksums.json', expected)
    print('Verified input files', len(expected), flush=True)


def replay(df, p, k):
    old = pd.read_csv(old_run(p, k) / 'restart_log.csv')
    first = df.iloc[:12]
    for col, old_col in [('selected_ids','selected_ids'), ('seed','seed'), ('swaps','swaps')]:
        assert np.array_equal(first[col], old[old_col]), (p, k, col)
    assert np.allclose(first.objective, old.objective_person_m, rtol=1e-12)


def benchmark():
    for folder in ['qa', 'starts', 'tables', 'figures']:
        (OUT / folder).mkdir(exist_ok=True, parents=True)
    load()
    verify_inputs()
    run_batch((20, 0, 0, 1))
    run_batch((20, 0, 1, 2))
    times = []
    for p in COUNTS:
        for k in [0, 1]:
            df = pd.DataFrame(run_batch((p,k,0,12)))
            replay(df, p, k)
            times.append(dict(p=p, model=MODELS[k], starts=12, mean_s=df.runtime_s.mean(),
                              serial_1000_s=df.runtime_s.sum()*1000/12, replay='PASS'))
            print(times[-1], flush=True)
    pd.DataFrame(times).to_csv(OUT / 'qa/benchmark.csv', index=False)


def search(n, workers):
    load()
    assert n >= 12 and (OUT / 'qa/benchmark.csv').exists()
    config = dict(starts=n, workers=workers, counts=COUNTS, models=MODELS,
                  alpha=1, matrix_sha256=CFG['matrix_sha256'], seed=CFG['seed'],
                  max_swaps=CFG['max_swaps'], script_sha256=sha(__file__),
                  seed_rule='seed + 1000*p + 1000*(exponent > 0) + zero-based start index',
                  timing='Wall seconds including initialization and descent, excluding assertions. Pilot excluded.',
                  first_start='A uses greedy. Alternatives start from the archived 12-start A set for identical replay.',
                  remaining_starts='Odd indices seed each block then add greedily. Even indices fill randomly without replacement.',
                  objective='Sum of weighted distance in meters. A uses P. Alternatives use P*(1+SVI**exponent).')
    path = OUT / 'search_config.json'
    if path.exists():
        assert json.loads(path.read_text()) == json.loads(json.dumps(config))
    else:
        save_json(path, config)
    with ProcessPoolExecutor(max_workers=workers, initializer=load) as pool:
        for p in COUNTS:
            for k, name in MODELS.items():
                path = OUT / 'starts' / f'p{p:03}_{name}.csv'
                completed = len(pd.read_csv(path)) if path.exists() else 0
                jobs = [(p,k,i,min(i+10,n)) for i in range(completed,n,10)]
                tic = time.perf_counter()
                with path.open('a', newline='') as f:
                    for batch in pool.map(run_batch, jobs):
                        writer = csv.DictWriter(f, fieldnames=list(batch[0]))
                        if not completed:
                            writer.writeheader()
                        writer.writerows(batch)
                        f.flush()
                        completed += len(batch)
                        if completed % 250 == 0:
                            print(p, name, completed, round(time.perf_counter()-tic, 1), flush=True)
                df = pd.read_csv(path)
                assert np.array_equal(df.start_index, np.arange(n))
                if k < 2:
                    replay(df, p, k)
                print('Complete', p, name, df.objective.min(), df.selected_ids.nunique(), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['benchmark', 'search'])
    parser.add_argument('--starts', type=int, default=1000)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    if args.mode == 'benchmark':
        benchmark()
    else:
        search(args.starts, args.workers)
