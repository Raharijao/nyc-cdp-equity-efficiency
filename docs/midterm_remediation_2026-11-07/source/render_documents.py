"""Render submission documents in native Word; no scientific code runs."""
from pathlib import Path
import argparse,json,sys
import win32com.client
import pypdfium2 as pdfium
from pypdf import PdfReader
sys.stdout.reconfigure(encoding='utf-8')
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--qa',type=Path,required=True);a=ap.parse_args()
out=a.out.resolve();qa=a.qa.resolve();qa.mkdir(parents=True,exist_ok=True)
word=win32com.client.DispatchEx('Word.Application');word.Visible=False;word.DisplayAlerts=0
summary=[]
try:
    for path in sorted(out.glob('*REVISED*.docx')):
        doc=word.Documents.Open(str(path),ReadOnly=True,AddToRecentFiles=False)
        try:
            doc.Repaginate();pdf=out/(path.stem+'.pdf');doc.ExportAsFixedFormat(str(pdf),17)
        finally:doc.Close(False)
        reader=PdfReader(pdf);texts=[p.extract_text() for p in reader.pages]
        target=qa/path.stem;target.mkdir(exist_ok=True)
        (target/'page_text.json').write_text(json.dumps(texts,indent=2,ensure_ascii=False),encoding='utf-8')
        pd=pdfium.PdfDocument(str(pdf))
        for i in range(len(pd)):pd[i].render(scale=1.6).to_pil().save(target/f'page-{i+1}.png')
        summary.append({'file':path.name,'pages':len(reader.pages),'words_per_page':[len(t.split()) for t in texts]})
finally:word.Quit()
(qa/'render_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
