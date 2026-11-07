import sys,json
from pathlib import Path
sys.path.insert(0,'work/python_packages');import pandas as pd
r=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency');a=json.loads((r/'docs/current_artifacts.json').read_text(encoding='utf-8'));t=pd.read_csv(r/a['core_directory']/'tract_svi_join.csv',dtype={'GEOID':str});x=pd.read_csv('outputs/approach_a_spatial_qa_2026-10-19/tables/demand_components_without_QA_superset_access.csv',dtype={'GEOID':str});x=x[x.method.eq('largest_component_point_on_surface')].merge(t[['GEOID','NTAName','CTLabel']],on='GEOID');print(x[['GEOID','borough','E_TOTPOP','RPL_THEMES','network_component_size','snap_m','NTAName']].to_string(index=False))
