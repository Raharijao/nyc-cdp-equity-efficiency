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
    # Record the exact-solver benchmark separately from the scientific runs.
    technical={'run_id':'full_MILP_p20_benchmark','p':20,'alpha':0,'status':'TIME_LIMIT_NO_INCUMBENT' if benchmark['status']==1 and benchmark['objective_mean_km'] is None else str(benchmark['status']),'attempt_type':'TECHNICAL_BENCHMARK','seconds':benchmark['elapsed_seconds'],'globally_optimal':False}
    pd.concat([sci,pd.DataFrame([technical])],ignore_index=True).to_csv(OUT/'all_attempts_manifest.csv',index=False)
    snapshots=OUT/'evidence/implementation';snapshots.mkdir(exist_ok=True)
    for p in Path('src/models').glob('*.py'):shutil.copy2(p,snapshots/p.name)
    for p in [Path('requirements-modeling.txt'),Path('docs/modeling/experiment_config.json'),Path('docs/modeling_decision_memo_2026-10-28.md'),Path('docs/references/06_modeling_execution_authorization_2026-10-28.txt')]:shutil.copy2(p,snapshots/p.name)
    (OUT/'README.md').write_text(
        'Preliminary p-median results. See tables/, figures/, maps/, and all_attempts_manifest.csv.\n'
        'The validated solutions are one-swap local optima; none is certified globally optimal.\n',
        encoding='utf-8')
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
    old=[r for r in old if r['category']!='pmedian_modeling_2026_10_28']
    for p in sorted(OUT.rglob('*.csv')):
        old.append({'category':'pmedian_modeling_2026_10_28','repository_path':p.as_posix(),'original_path':'','bytes':p.stat().st_size,'sha256':sha(p),'intake_date':'2026-10-28','source_reference':'approved_midterm_matrix_2026-10-25; modeling execution authorization 2026-10-28','status':'DERIVED_VALIDATED_HEURISTIC_RESULT','notes':'Same frozen matrix/cohort/candidates. See experiment config, run logs and report. No global optimality claim.'})
    with manifest.open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(old)
    print('Package verified:',zip_path,'files',len(checks)+1,'bytes',zip_path.stat().st_size,flush=True)

if __name__=='__main__':main()
