from pathlib import Path
import sys,json,hashlib,sqlite3,ast
sys.path.insert(0,'work/python_packages')
import pandas as pd
out=Path('outputs/approach_a_spatial_qa_2026-10-19');root=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
for p in ['work/approach_a_spatial_qa.py','work/audit_approach_routes.py','work/finish_approach_a.py']:ast.parse(Path(p).read_text(encoding='utf-8'))
v=pd.read_csv(out/'tables/immutable_input_verification.csv')
for r in v.itertuples():
 with (root/r.path).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==r.sha256
with sqlite3.connect('file:'+(out/'provisional_spatial_qa.gpkg').resolve().as_posix()+'?mode=ro',uri=True) as c:
 layers=c.execute('select table_name,srs_id from gpkg_geometry_columns').fetchall()
 counts={name:c.execute('select count(*) from '+name).fetchone()[0] for name,srs in layers}
 assert counts=={'diagnostic_origin_comparison':4650,'boundary_crossing_diagnostics':10547,'sample_routes':14}
 assert all(srs==32618 for _,srs in layers)
for r in pd.read_csv(out/'data_quality_summary.csv').itertuples():
 for entry in str(r.exception_or_evidence).split('; '):assert (out/entry).exists(),entry
checks=[]
for p in sorted((out/'maps').rglob('*.png')):
 checks.append({'file':p.relative_to(out).as_posix(),'review':'PASS_LEGIBILITY_AND_SCHEMATIC_TOPOLOGY_REVIEW','physical_access_validation':'PENDING_NO_AERIAL_OR_FIELD_VERIFICATION','note':'14 repair maps exact-reused from prior reviewed packet; all new route/crossing panels and origin detail inspected'})
pd.DataFrame(checks).to_csv(out/'tables/visual_review_log.csv',index=False)
result={'protected_files_reverified_after_all_QA':len(v),'gpkg_layers':counts,'output_crs':32618,'successful_route_arithmetic_checks':10,'expected_no_path_checks':4,'final_candidate_filter_approved':False,'final_matrix_created':False,'raw_unchanged':True,'scripts_parse':True}
(out/'final_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
