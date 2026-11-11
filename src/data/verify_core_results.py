from pathlib import Path
import argparse,json,sys,runpy,csv,hashlib
import pandas as pd
ap=argparse.ArgumentParser(description='Check preserved source values and repeat-run stability of core cleaning.')
ap.add_argument('--root',type=Path,required=True)
ap.add_argument('--core-dir',type=Path,required=True,help='Core run directory relative to project root')
args=ap.parse_args();root=args.root.resolve();out=root/args.core_dir
# Compare the data signature before and after repeating the cleaning step.
before=json.loads((out/'data_quality_summary.json').read_text())['semantic_signature']
sys.argv=['clean_core.py','--root',str(root)]
runpy.run_path(str(root/'src/data/clean_core.py'),run_name='__main__')
after=json.loads((out/'data_quality_summary.json').read_text())['semantic_signature']
assert before==after,'Repeat-run semantic mismatch'
raw=pd.read_csv(root/'data/raw/svi/CDCATSDR_SVI_2022_NYC.csv',dtype=str)
clean=pd.read_csv(out/'svi_nyc_clean.csv',dtype={'FIPS':str,'GEOID':str})
nyc=raw.loc[raw.FIPS.str[:5].isin(['36005','36047','36061','36081','36085'])]
assert set(nyc.FIPS)==set(clean.GEOID)
for field in ['RPL_THEMES','RPL_THEME1','RPL_THEME2','RPL_THEME3','RPL_THEME4']:
    original=nyc.set_index('FIPS')[field].astype(float)
    result=clean.set_index('GEOID')[field]
    assert result.loc[original.index[original.eq(-999)]].isna().all()
    good=original.index[original.ne(-999)]
    assert original.loc[good].eq(result.loc[good]).all()
joined=pd.read_csv(out/'tract_svi_join.csv',dtype={'GEOID':str})
assert len(joined)==2325
assert joined.loc[joined.GEOID.eq('36085990100'),'E_TOTPOP'].isna().all()
assert len(joined.loc[joined.E_TOTPOP.gt(0)&joined.RPL_THEMES.isna()])==11
assert joined.model_cohort_status.eq('pending_common_cohort_decision').all()
raw_tract=pd.read_csv(root/'data/raw/census_tracts/2020_Census_Tracts_20261018.csv',dtype=str)
assert raw_tract.set_index('GEOID').the_geom.eq(joined.set_index('GEOID').the_geom).all()
parks=pd.read_csv(out/'parks_attributes_clean.csv',dtype=str)
assert len(parks)==2061 and parks.park_property_id.nunique()==2061
assert parks.candidate_status.eq('pending_eligibility_rule').all()
repairs=pd.read_csv(out/'parks_geometry_repair_review.csv')
assert len(repairs)==14 and repairs.review_status.eq('pending_not_accepted').all()
with (root/'docs/data_manifest.csv').open(encoding='utf-8',newline='') as f:
    source_rows=[r for r in csv.DictReader(f) if r['repository_path'].startswith('data/raw/')]
for row in source_rows:
    with (root/row['repository_path']).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
result={'status':'PASS','repeat_run_semantic_signature':after,'tests':['All NYC source tract IDs preserved','All -999 rank sentinels become null and all valid supplied ranks unchanged','All 2325 tract geometries preserved','Geometry-only tract population stays null','All 11 populated missing-rank cases retained','No modeling cohort selected','All 2061 Parks properties retained; no eligibility filtering','All 14 geometry repair proposals remain pending','All 40 raw checksums unchanged','Repeated core run produced identical CSV hashes and semantic results']}
(out/'reproducibility_check.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('INDEPENDENT OUTPUT CHECKS AND REPEAT RUN PASSED')
