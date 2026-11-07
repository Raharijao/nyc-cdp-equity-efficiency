import sys,json,sqlite3
from pathlib import Path
sys.path.insert(0,'work/python_packages')
import geopandas as gpd,pandas as pd
r=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
a=json.loads((r/'docs/current_artifacts.json').read_text(encoding='utf-8'))
p=r/a['preferred_network_gpkg']
c=sqlite3.connect(p)
print(c.execute('select table_name from gpkg_contents').fetchall())
for table in ['nodes','edges']:
 print(table,c.execute('pragma table_info('+table+')').fetchall())
print(c.execute('select highway,count(*) from edges group by highway order by count(*) desc limit 20').fetchall())
print(pd.read_csv(r/'outputs/integration_diagnostics_2026-10-19/tables/tract_origin_diagnostics.csv',nrows=1).columns.tolist())
print((p.parent/'checksums.json').read_text()[:2000])
