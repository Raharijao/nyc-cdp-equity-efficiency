from pathlib import Path
import json,shutil
root=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
p=root/'docs/cleaning_decisions.json';d=json.loads(p.read_text())
evidence=json.loads((root/'data/interim/svi_rank_provenance/rank_universe_verification.json').read_text())
assert evidence['status']=='VERIFIED_MATCH_TO_OFFICIAL_NEW_YORK_STATE_RANKS'
assert evidence['source_sha256']==evidence['intake_sha256']
d['svi_ranking_universe']='New York state; verified byte-identical official CDC 2022 New York extract'
d['svi_ranking_universe_evidence']='data/interim/svi_rank_provenance/rank_universe_verification.json'
p.write_text(json.dumps(d,indent=2),encoding='utf-8')
p=root/'docs/implementation_priorities.md'
p.write_text(p.read_text().replace('- SVI percentile ranking-universe provenance; statewide coverage alone does not establish the comparison universe.','- SVI ranking-universe provenance is now resolved: the full intake file is byte-identical to CDC\'s official New York 2022 extract. Interpret the supplied ranks within New York state, not nationally. Original download history is still unknown.'),encoding='utf-8')
shutil.copy2(Path(__file__).parent/'clean_core.py',root/'src/data/clean_core.py')
print('SVI state ranking provenance resolved by exact file hash match.')
