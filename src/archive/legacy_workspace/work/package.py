from pathlib import Path
import json,hashlib
out=Path(__file__).resolve().parent.parent/'outputs/NYC_pedestrian_network'
d=json.loads((out/'network_metadata.json').read_text())
text='''NYC PEDESTRIAN NETWORK — 2026-10-18

Canonical analysis network: nyc_walk_2026-10-18.graphml
GIS inspection copy: nyc_walk_2026-10-18.gpkg (nodes and directed edges)
Documentation: network_metadata.json and validation_report.txt
Source archive: source_cache/ (exact Overpass JSON and boundary responses)

Load without downloading again:
    import osmnx as ox
    G = ox.load_graphml("nyc_walk_2026-10-18.graphml")

Install dependencies if necessary:
    python -m pip install -r requirements.txt

All edge lengths are in meters. Disconnected components are intentionally retained.
Method: OSMnx walk filter, augmented with cycleways explicitly tagged foot=yes,
foot=designated, or foot=permissive. Source responses are combined before graph
simplification to preserve junctions. No artificial connections were created.
The supplemental query used a bounding box covering NYC plus its 500-meter buffer;
the combined network was then truncated to the archived NYC municipal boundary.

acquire_network.py can reconstruct the network using the adjacent source_cache.
Running it overwrites the network files and metadata. Preserve a copy first.
fetch_supplement.py documents the supplemental query; rerunning it downloads live data.
The frozen GraphML and archived JSON, rather than a fresh download, define this dataset.

No walking times, census-tract/park snapping, or p-median optimization are included.
Major crossing checks are structural screens and do not establish complete or
field-verified pedestrian coverage. See the validation report for actual results.
No statewide .osm.pbf was downloaded; the exact Overpass source responses are included.

Source: OpenStreetMap contributors
License: Open Database License (ODbL) 1.0
https://www.openstreetmap.org/copyright
OSMnx: https://osmnx.readthedocs.io/en/stable/user-reference.html
'''
(out/'README.txt').write_text(text,encoding='utf-8')
d['files']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in out.iterdir() if p.is_file() and p.name not in ['network_metadata.json','SHA256SUMS.txt']}
(out/'network_metadata.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
manifest=[]
for p in sorted(out.rglob('*')):
    if p.is_file() and p.name!='SHA256SUMS.txt':
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        manifest.append(digest+'  '+p.relative_to(out).as_posix())
(out/'SHA256SUMS.txt').write_text('\n'.join(manifest)+'\n',encoding='utf-8')
print('Packaged',len(manifest),'files',sum(p.stat().st_size for p in out.rglob('*') if p.is_file()),'bytes')
