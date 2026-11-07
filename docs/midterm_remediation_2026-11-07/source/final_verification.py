"""Check presentation against source results and confirm scientific file integrity."""
from pathlib import Path
import csv,hashlib,json,re,shutil,sys,argparse
from docx import Document
from pypdf import PdfReader
sys.stdout.reconfigure(encoding='utf-8')
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--qa',type=Path,required=True);args=ap.parse_args()
REPO=args.repo.resolve();OUT=args.out.resolve();QA=args.qa.resolve()
before=json.loads((QA/'integrity_before.json').read_text(encoding='utf-8'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
after={rel:sha(REPO/rel) for rel in before};assert after==before
paper=Document(OUT/'DATA_698_Midterm_Paper_REVISED_2026-11-07.docx')
old=Document(OUT/'pre_remediation/DATA_698_Midterm_Paper_2026-10-28.docx')
def firstsections(d):
    a=[]
    for p in d.paragraphs:
        if p.text=='3 Data and modeled population':break
        a.append(p._p.xml)
    return a
assert firstsections(paper)==firstsections(old)
walk=Document(OUT/'DATA_698_Walkthrough_REVISED_2026-11-07.docx')
alltext='\n'.join(p.text for d in [paper,walk] for p in d.paragraphs)
for term in ['endpoint chord','normalized vertical','log₂(p)','weak-transition','A minus B','approved screen','approved restriction','approved routing','approved origin','approved node','approved primary']:
    assert term not in alltext,term
assert 'essentially unchanged' in alltext and '250 m' in alltext and 'researcher-selected' in alltext
assert len(paper.tables)==6 and len(paper.inline_shapes)==3
assert len(PdfReader(OUT/'DATA_698_Midterm_Paper_REVISED_2026-11-07.pdf').pages)==12
assert len(PdfReader(OUT/'DATA_698_Walkthrough_REVISED_2026-11-07.pdf').pages)==2
with (REPO/'outputs/modeling_2026-10-28/tables/table3_paired_A_B_comparison.csv').open(encoding='utf-8-sig',newline='') as f:pairs=list(csv.DictReader(f))
for row,r in zip(paper.tables[2].rows[1:],pairs):
    actual=row.cells[3].text.replace('−','-')
    delta=[float(r['mean_B_m'])-float(r['mean_A_m']),float(r['high_SVI_mean_B_m'])-float(r['high_SVI_mean_A_m'])]
    expected=' / '.join(f'{x:+,.1f}' for x in delta)
    assert actual==expected
assert '5,000' not in '\n'.join(c.text for row in paper.tables[3].rows for c in row.cells)
with (REPO/'outputs/modeling_2026-10-28/tables/table2_exploratory_p.csv').open(encoding='utf-8-sig',newline='') as f:baseline=list(csv.DictReader(f))
assert round(float(baseline[0]['population_within_5000m_pct']),1)==65.7
# Preserve identical embedded figure bytes; no graphic needed relabeling.
import zipfile
with zipfile.ZipFile(OUT/'DATA_698_Midterm_Paper_REVISED_2026-11-07.docx') as a,zipfile.ZipFile(OUT/'pre_remediation/DATA_698_Midterm_Paper_2026-10-28.docx') as b:
    assert {n:a.read(n) for n in a.namelist() if n.startswith('word/media/')}=={n:b.read(n) for n in b.namelist() if n.startswith('word/media/')}
report={'protected_files_verified_unchanged':len(before),'optimization_rerun':False,'matrix_changed':False,'selected_facility_sets_changed':False,'tract_assignments_changed':False,'scientific_numeric_findings_changed':False,'display_rounding_changed':True,'introduction_literature_and_research_question_unchanged':True,'distance_change_sign':'B minus A','paper_pages':12,'walkthrough_pages':2,'original_figures_reused_identically':True,'new_table_count':6,'status':'PASS'}
(QA/'integrity_after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
(QA/'final_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
