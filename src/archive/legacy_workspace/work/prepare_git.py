from pathlib import Path
import csv,hashlib
p=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
with (p/'docs/data_manifest.csv').open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
for row in rows:
    with (p/row['repository_path']).open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
    assert actual==row['sha256'],row['repository_path']
ignore=p/'.gitignore'
extra='''
# Backup protection for data/network exports or archives outside data/.
*.graphml
*.gpkg
*.osm
*.pbf
*.shp
*.shx
*.dbf
*.sbn
*.sbx
*.gdb/
*.geodatabase
*.tif
*.tiff
*.parquet
*.feather
*.npy
*.npz
*.pkl
*.pickle
*.zip
*.7z
*.rar
*.tar
*.gz
*.bz2
*.xz
*.log
*.pem
*.key
'''
if '# Backup protection' not in ignore.read_text():ignore.write_text(ignore.read_text()+extra,encoding='utf-8')
readme=p/'README.md'
s=readme.read_text().replace('No files have been staged or committed, and no GitHub remote has been created. Review the proposal and public-release suitability before publishing.','The initial commit includes project documentation, environment specifications, and folder placeholders. Raw datasets and generated outputs remain local. The GitHub repository is intended to be private; review public-release suitability before changing visibility. See docs/git_tracking_review.md for the reviewed tracking policy.')
readme.write_text(s,encoding='utf-8')
review='''# Git tracking review — 2026-10-18

The entire project tree, existing ignore rules, and intake manifest were reviewed before the initial commit. All 40 source-file checksums matched the intake manifest. No local datasets were deleted or modified.

## Included in the initial commit

- README.md, AGENTS.md, .gitignore, and requirements.txt.
- docs/data_manifest.csv, docs/decision_log.md, docs/git_tracking_proposal.csv, and this review.
- Existing .gitkeep placeholders under data/, notebooks/, src/, outputs/, and docs/.

## Excluded from GitHub

- All 40 raw intake files under data/raw/: SVI CSV/documentation, tract geometry CSV/documentation, Parks Properties CSV/dictionary, Walk-to-a-Park service-area shapefile components/CSV/dictionary, and the complete OSM bundle.
- All contents of data/interim/, data/processed/, and outputs/ except folder placeholders.
- Python environments/caches, notebook checkpoints, editor/OS state, .env files, private keys, and logs.
- Backup extension rules protect GIS/network exports, raster data, binary matrices, archives, and serialized data outside the data directories.

Largest excluded artifacts: GraphML 464,651,564 bytes; GeoPackage 327,122,944 bytes; raw OSM Overpass JSON 180,354,325 bytes. Total raw intake: 996,482,240 bytes. No Git LFS uploads are needed for this initial commit.

The manifest intentionally contains local source paths and hashes for provenance. The repository must remain private for now. No raw dataset publication is authorized by the initial repository setup.
'''
(p/'docs/git_tracking_review.md').write_text(review,encoding='utf-8')
log=p/'docs/decision_log.md'
log.write_text(log.read_text()+'''\n## 2026-10-18 — Git/GitHub setup authorization

- User authorized the initial project-only commit and creation/push of a private GitHub repository named nyc-cdp-equity-efficiency.
- Reviewed the complete project, strengthened ignore rules, and verified all 40 intake hashes before staging. Raw data and generated artifacts remain excluded; no data/raw/ files were edited.
- Track project documentation, environment specifications, and folder placeholders. See git_tracking_review.md. main is the initial branch. Keep the remote private.
''',encoding='utf-8')
print('Prepared documentation/ignore rules; all 40 raw files unchanged.')
