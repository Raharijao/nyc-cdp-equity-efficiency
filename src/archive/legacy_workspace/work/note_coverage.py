from pathlib import Path
import json,shutil
r=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency');o=Path('outputs/approach_a_spatial_qa_2026-10-19');a=json.loads((r/'docs/current_artifacts.json').read_text(encoding='utf-8'));shutil.copy2(r/a['preferred_network_metadata'],o/'frozen_network_metadata_COPY.json')
p=o/'methodology_PROVISIONAL.md'
s=p.read_text(encoding='utf-8');s+='\nThe new graph_borough_coverage.csv uses the dissolved prepared Census tract footprint for borough assignment; its unassigned row records nodes outside those tract polygons. Counts may differ from the original frozen network metadata, which used archived borough boundaries. The original metadata is copied alongside this report. Neither coverage overlay alone certifies every pedestrian connection.\n';p.write_text(s,encoding='utf-8')
