"""Single project-root command; reuse completed scientific runs and benchmark."""
from pathlib import Path
import subprocess,sys

def main():
    root=Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable,'src/models/run_experiments.py'],cwd=root,check=True)
    if not (root/'outputs/modeling_2026-10-28/evidence/full_milp_pilot_benchmark.json').exists():
        log=root/'outputs/modeling_2026-10-28/logs/full_milp_pilot.txt'
        with log.open('w',encoding='utf-8') as f:subprocess.run([sys.executable,'src/models/benchmark_milp.py'],cwd=root,stdout=f,stderr=subprocess.STDOUT,check=True)
    subprocess.run([sys.executable,'src/models/report_results.py'],cwd=root,check=True)
    subprocess.run([sys.executable,'src/models/package_results.py'],cwd=root,check=True)

if __name__=='__main__':main()
