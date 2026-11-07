import sys
sys.path.insert(0,'work/python_packages');import pandas as pd
from pathlib import Path
r=Path('outputs/focused_reachability_review_2026-10-19/tables');w=pd.read_csv(r/'original_component_source_way_tags_44_origins.csv');print(w[w.indoor.notna()|w.level.notna()][['original_component_id','osm_way_id','highway','indoor','level','foot','access']].to_string(index=False))
