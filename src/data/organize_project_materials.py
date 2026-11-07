"""Copy missing historical task materials without moving/deleting existing files.

One-time organization utility. External roots are explicit provenance locations;
this is not a pipeline dependency. Libraries, tool binaries, Git and caches are
not research artifacts. Identical files already in the project are indexed.
"""
from pathlib import Path
import csv, hashlib, json, shutil
from collections import Counter
from importlib import metadata

ROOT=Path(__file__).resolve().parents[2]
LEGACY=Path(r'C:\Users\rahar\Documents\Codex\2026-10-18\new-chat')
ATTACH=Path(r'C:\Users\rahar\.codex\attachments')

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    excluded={'.git','__pycache__','python_packages','github-cli','.venv','node_modules'}
    def files(root):
        return sorted(p for p in root.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(root).parts))
    existing=files(ROOT); byhash={}; before={}
    for p in existing:
        h=sha(p); before[p.relative_to(ROOT).as_posix()]=h
        byhash.setdefault((p.stat().st_size,h),p)
    records=[]
    def preserve(source,target,category,force_reference=False):
        h=sha(source); key=(source.stat().st_size,h)
        if key in byhash and not force_reference:
            dest=byhash[key];action='ALREADY_PRESENT_BYTE_IDENTICAL'
        else:
            dest=ROOT/target
            if dest.exists():
                if sha(dest)!=h:raise RuntimeError(f'Refusing overwrite: {dest}')
                action='ALREADY_PRESENT_BYTE_IDENTICAL'
            else:
                dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
                assert sha(dest)==h;action='COPIED_AND_HASH_VERIFIED'
            byhash.setdefault(key,dest)
        records.append({'category':category,'original_path':str(source),'project_path':dest.relative_to(ROOT).as_posix(),'bytes':source.stat().st_size,'sha256':h,'action':action})
    for p in files(LEGACY):
        rel=p.relative_to(LEGACY)
        if p.suffix=='.py':dest=Path('src/archive/legacy_workspace')/rel
        else:dest=Path('outputs/archive/legacy_workspace')/rel
        preserve(p,dest,'historical_task_workspace')
    references=[
        (Path(r'C:\Users\rahar\Desktop\Fall 2026\DATA698_Proposal.docx'),'DATA698_Proposal.docx'),
        (ROOT/'Data_Cleaning_and_Integration_Plan_Gate0_Revised.docx','Data_Cleaning_and_Integration_Plan_Gate0_Revised.docx'),
        (ATTACH/'8eb858ae-716a-4b05-841a-db1cd2ab5fae/Pasted text.txt','01_pedestrian_network_instructions.txt'),
        (ATTACH/'8c4892ee-dddf-4dfa-882b-cf9fe1794d89/Pasted text.txt','02_repository_setup_guidance.txt'),
        (ATTACH/'f6cab122-8fc4-42ca-8f35-a04285dcd17e/Pasted text.txt','03_integration_feedback.txt'),
        (ATTACH/'d83771c7-6737-4d2e-b66c-2c28f4de7d0b/Pasted text.txt','04_integration_planning_feedback.txt'),
        (ATTACH/'3da39da9-a579-4191-84e6-0feed49b927e/Pasted text.txt','05_project_lead_midterm_approval.txt')]
    for p,name in references:
        if not p.exists():raise FileNotFoundError(p)
        preserve(p,Path('docs/references')/name,'project_reference',True)
    for p in (ROOT/'work').glob('*.py'):
        preserve(p,Path('src/archive/project_work')/p.name,'historical_code_generator',True)
    # Manifest maps every inspected external file to a verified in-project copy.
    out=ROOT/'docs/project_materials_manifest.csv'
    with out.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    runtime=LEGACY/'work/python_packages'
    packages=sorted([{'name':d.metadata['Name'],'version':d.version} for d in metadata.distributions(path=[str(runtime)])],key=lambda r:r['name'].lower())
    (ROOT/'docs/environment').mkdir(exist_ok=True)
    (ROOT/'docs/environment/observed_gis_package_inventory.json').write_text(json.dumps({'purpose':'Observed historical GIS runtime package inventory, not a tested fresh-install lockfile','source_directory':str(runtime),'packages':packages,'library_binaries_copied':False,'project_requirements':['requirements.txt','requirements-diagnostics.txt']},indent=2),encoding='utf-8')
    # Organization must leave every previously existing file byte-identical.
    modified=[p for p,h in before.items() if sha(ROOT/p)!=h]
    assert not modified,modified
    summary={'date':'2026-10-25','external_files_and_references_examined':len(records),'actions':dict(Counter(r['action'] for r in records)),'copied_bytes':sum(r['bytes'] for r in records if r['action']=='COPIED_AND_HASH_VERIFIED'),'previously_existing_files_verified_unchanged':len(before),'excluded_runtime_directories':sorted(excluded),'deleted_or_moved_files':0,'raw_or_frozen_source_changes':False}
    (ROOT/'docs/project_organization_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
