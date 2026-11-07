"""Register and checksum completed modeling outputs without changing inputs."""
from pathlib import Path
import csv,json,hashlib,shutil,zipfile
import pandas as pd

OUT=Path('outputs/modeling_2026-10-28')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2),encoding='utf-8')
def main():
    qa=pd.read_csv(OUT/'tables/independent_solution_validation.csv')
    assert len(qa)==10 and qa.status.eq('PASS').all()
    summary=json.loads((OUT/'results_summary.json').read_text())
    inp=json.loads((OUT/'evidence/input_checksums.json').read_text())
    for p,h in inp.items():assert sha(p)==h,p
    benchmark=json.loads((OUT/'evidence/full_milp_pilot_benchmark.json').read_text())
    sci=pd.read_csv(OUT/'experiment_manifest.csv');sci['attempt_type']='SCIENTIFIC_SPECIFICATION'
    technical={'run_id':'full_MILP_p20_benchmark','p':20,'alpha':0,'status':'TIME_LIMIT_NO_INCUMBENT' if benchmark['status']==1 and benchmark['objective_mean_km'] is None else str(benchmark['status']),'attempt_type':'TECHNICAL_BENCHMARK','seconds':benchmark['elapsed_seconds'],'globally_optimal':False}
    pd.concat([sci,pd.DataFrame([technical])],ignore_index=True).to_csv(OUT/'all_attempts_manifest.csv',index=False)
    snapshots=OUT/'evidence/implementation';snapshots.mkdir(exist_ok=True)
    for p in Path('src/models').glob('*.py'):shutil.copy2(p,snapshots/p.name)
    for p in [Path('requirements-modeling.txt'),Path('docs/modeling/experiment_config.json'),Path('docs/modeling_decision_memo_2026-10-28.md'),Path('docs/references/06_modeling_execution_authorization_2026-10-28.txt')]:shutil.copy2(p,snapshots/p.name)
    (OUT/'README.md').write_text('''# Completed preliminary p-median experiments

Start with `reports/midterm_methods_results.md`, `reports/paper_tables.md` and `figure_gallery.html`. Ten scientific specifications passed independent QA; none is certified globally optimal. The separate full MILP benchmark hit its time limit without an incumbent. See `all_attempts_manifest.csv` for both successful scientific runs and the unsuccessful technical benchmark.

- `runs/`: selections, all tract assignments, metrics, independent-reconstruction checks, 12-start logs and best checkpoints for each specification.
- `tables/`: five paper tables, per-tract A/B changes, facility changes, worst-served cases and independent solution validation.
- `figures/`, `maps/`: five high-resolution PNG and vector SVG figures; plotted data are in tables and the checksummed matrix geography layers referenced in the code.
- `reports/`: methods/results/discussion draft, formatted paper tables and code walkthrough.
- `logs/`, `evidence/`: solver output, software versions, exact input hashes, computational tests and implementation snapshot.
- `checksums.json`: SHA-256 for every delivered file except the checksum file itself.

Run from the repository root: `python src/models/run_modeling.py`. Use Python 3.12 and `requirements-modeling.txt`. This reuses completed runs and never reruns upstream cleaning, network acquisition or matrix construction. Change the output version before changing the scientific design. See `reports/code_walkthrough.md` for the full explanation.

Source matrix: `outputs/approved_midterm_matrix_2026-10-25/preliminary_walking_distance_m.npz`, SHA-256 c49693f7130f5b5d036b0606a590aa1b1939a38bcda0f1b379bfc36496200729. Both models use its exact cohort and property keys. Infinite costs remain forbidden. No source data or input matrix is included twice in this package.
''',encoding='utf-8')
    checks={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='checksums.json'}
    dump(OUT/'checksums.json',checks)
    zip_path=OUT.with_suffix('.zip')
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(OUT.parent).as_posix())
    with zipfile.ZipFile(zip_path) as z:assert z.testzip() is None
    dump(OUT.with_name(OUT.name+'_delivery_checksums.json'),{'zip':zip_path.as_posix(),'sha256':sha(zip_path),'bytes':zip_path.stat().st_size})
    artifact=Path('docs/current_artifacts.json');a=json.loads(artifact.read_text())
    a['modeling_readiness']='PRELIMINARY_MODELING_COMPLETED_VALIDATED_HEURISTIC_RESULTS'
    a['pmedian_modeling_2026_10_28']={'directory':OUT.as_posix(),'report':(OUT/'reports/midterm_methods_results.md').as_posix(),'summary':(OUT/'results_summary.json').as_posix(),'status':summary['status'],'scientific_runs':10,'main_p':summary['main_p'],'representative_p':summary['representative_p'],'globally_certified_optima':0,'all_input_artifacts_preserved':True,'package':zip_path.as_posix()}
    dump(artifact,a)
    manifest=Path('docs/data_manifest.csv')
    with manifest.open(newline='',encoding='utf-8-sig') as f:old=list(csv.DictReader(f));fields=list(old[0])
    # Refresh only this phase's manifest rows if reporting is regenerated.
    old=[r for r in old if r['category']!='pmedian_modeling_2026_10_28']
    for p in sorted(OUT.rglob('*.csv')):
        old.append({'category':'pmedian_modeling_2026_10_28','repository_path':p.as_posix(),'original_path':'','bytes':p.stat().st_size,'sha256':sha(p),'intake_date':'2026-10-28','source_reference':'approved_midterm_matrix_2026-10-25; modeling execution authorization 2026-10-28','status':'DERIVED_VALIDATED_HEURISTIC_RESULT','notes':'Same frozen matrix/cohort/candidates. See experiment config, run logs and report. No global optimality claim.'})
    with manifest.open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(old)
    print('Package verified:',zip_path,'files',len(checks)+1,'bytes',zip_path.stat().st_size,flush=True)

if __name__=='__main__':main()
