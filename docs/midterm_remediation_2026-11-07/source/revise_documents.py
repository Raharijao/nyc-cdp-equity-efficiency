"""Regenerate revised submission documents from preserved originals and saved CSVs.

No model execution or scientific output writes. Run with --repo and --out.
"""
from pathlib import Path
from copy import deepcopy
import argparse,csv,json,re,shutil,hashlib,sys
from docx import Document
from docx.text.paragraph import Paragraph
from docx.shared import Inches,Pt
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
REPO=args.repo.resolve();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
OLD=REPO/'docs/midterm_paper_2026-10-28';BACK=OUT/'pre_remediation';BACK.mkdir(exist_ok=True)
for path in OLD.iterdir():
    if path.is_file():
        dst=BACK/path.name
        if not dst.exists():shutil.copy2(path,dst)
        assert hashlib.sha256(dst.read_bytes()).digest()==hashlib.sha256(path.read_bytes()).digest()
TABLES=OUT/'tables';TABLES.mkdir(exist_ok=True)
def read(name):
    with (REPO/'outputs/modeling_2026-10-28/tables'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def savecsv(name,header,rows):
    with (TABLES/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
def pfind(prefix):
    found=[p for p in d.paragraphs if p.text.startswith(prefix)]
    assert len(found)==1,(prefix,len(found))
    return found[0]
def repl(prefix,text):pfind(prefix).text=text
def delete(prefix):
    p=pfind(prefix);p._p.getparent().remove(p._p)
def insert_after(anchor,text,style=None):
    e=OxmlElement('w:p');anchor._p.addnext(e);p=Paragraph(e,anchor._parent)
    if style:p.style=style
    p.text=text
    return p
def table_format(t,widths):
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    for ri,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
        if ri==0:trpr.append(OxmlElement('w:tblHeader'))
        for ci,c in enumerate(row.cells):
            c.width=Inches(widths[ci]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right']:
                x=OxmlElement('w:'+side);x.set(qn('w:val'),'single');x.set(qn('w:sz'),'4');x.set(qn('w:color'),'D9D9D9');b.append(x)
            pr.append(b);mar=OxmlElement('w:tcMar')
            for side,val in [('top','55'),('bottom','55'),('left','75'),('right','75')]:
                x=OxmlElement('w:'+side);x.set(qn('w:w'),val);x.set(qn('w:type'),'dxa');mar.append(x)
            pr.append(mar)
            if ri==0:
                x=OxmlElement('w:shd');x.set(qn('w:fill'),'E6E6E6');pr.append(x)
            for p in c.paragraphs:
                p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(0)
                p.alignment=WD_ALIGN_PARAGRAPH.CENTER if ci>1 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:r.font.size=Pt(12);r.bold=ri==0
def newtable(header,records,widths):
    t=d.add_table(rows=1,cols=len(header))
    for c,txt in zip(t.rows[0].cells,header):c.text=txt
    for record in records:
        for c,txt in zip(t.add_row().cells,record):c.text=str(txt)
    table_format(t,widths);return t
def update_table(t,header,records):
    assert len(header)==len(t.columns)
    for row in list(t.rows)[1:]:t._tbl.remove(row._tr)
    for c,txt in zip(t.rows[0].cells,header):c.text=txt
    for record in records:
        row=t.add_row()
        for c,txt in zip(row.cells,record):c.text=str(txt)
    # Preserve original geometry but apply the existing 12-point table style.
    table_format(t,[c.width.inches for c in t.columns])

d=Document(BACK/'DATA_698_Midterm_Paper_2026-10-28.docx')
original_first=[p._p.xml for p in d.paragraphs[:18]]
rq=pfind('The research question is:').text
repl('High SVI is defined','High SVI defines an evaluation subgroup: tracts with RPL_THEMES ≥ 0.75, at or above the 75th percentile of the New York State-relative ranking. It includes 963 tracts and 4,101,777 residents (47.72% of modeled population). It does not identify NYC’s highest-vulnerability quartile. The cutoff is researcher-selected, and neither SVI nor its multiplier is a ratio of emergency commodity need.')
repl('Potential sites are','Potential sites come from NYC Parks Properties Map (NYC Parks, n.d.). Its 2,061 source records represent 2,061 unique GISPROPNUM properties and geometry rows; none were merged or dissolved. Fourteen reviewed geometry repairs were applied to analysis copies while originals were preserved. Table 2 summarizes the implemented screen; category, subcategory, retirement, and jurisdiction decisions were evaluated together before the acreage test.')
anchor=pfind('Potential sites come')
cap=insert_after(anchor,'Table 2. Verified candidate screening sequence','Caption')
screen_header=['Screening rule','Rationale','Properties removed','Properties remaining']
screen_rows=[['Identity mapping','One GISPROPNUM per property','0','2,061'],['Combined attribute rules','Retain allowed category and jurisdiction combinations','1,116','945'],['At least one acre','Remove very small properties','316','629'],['Validated access proxy','Require a computational pedestrian connection','198','431']]
t=newtable(screen_header,screen_rows,[1.7,2.6,1.1,1.1]);cap._p.addnext(t._tbl)
savecsv('table2_candidate_screen.csv',screen_header,screen_rows)
repl('One acre of total','The one-acre minimum is a researcher-selected screening rule intended to remove very small properties from the candidate universe. It does not establish that one acre of total property area is operationally sufficient for a Commodity Distribution Point, or that NYCEM uses this threshold. The 198 eligible no-proxy properties remain outside the routable set. Source: property-level screening and repair records, October 25 integration outputs.')
repl('Routing uses the','Routing uses archived October 18, 2026 OpenStreetMap pedestrian data under its open database license (OpenStreetMap contributors, n.d.). Explicit pedestrian prohibitions and applicable private-access restrictions were excluded. Some conditional or ambiguous access cases remained in the primary study policy; their retention does not verify public access. Directed distances use the frozen network edge lengths.')
repl('Demand origins were','Demand origins were selected independently of candidate reachability. A point on the largest tract polygon was matched to an eligible retained network node inside that polygon. The 250 m limit is a researcher-selected tolerance limiting displacement of that representative point solely to reach an acceptable network node, not an external pedestrian-access standard. Eight reviewed alternatives were retained. Three origin-envelope cases and one local access-gap case remain temporary exclusions, alongside the separate Sea Gate hold; these do not establish physical unreachability.')
repl('For each property, routing','Property access is represented by computational boundary-crossing proxies, not verified operational entrances. Routing uses the minimum directed network distance over all validated proxies for a property; one is displayed on maps for clarity. Origin displacement is not added as an assumed walkable connector. Edge-offset and proxy-generation details remain in the repository.')
repl('The matrix contains','The frozen matrix has 827,895 finite pairs and 131,511 disconnected pairs. Median tract distance to the nearest candidate is about 566 m and the maximum about 6,681 m before fixed-p selection. These are modeled pedestrian-network meters from retained nodes to access proxies, not observed walking times or complete doorstep journeys.')
repl('Model A minimizes','Model A minimizes population-weighted distance. In Model B, α determines how strongly vulnerability changes relative priority through Pᵢ(1 + αSᵢ). The main interpretable scenario is α = 1; 0.5 and 2 represent weaker and stronger assumptions. None is empirically calibrated or uniquely correct. At α = 0, the weights reproduce Model A, so the baseline is reused.')
repl('The finite-pair structure','The validated pedestrian-distance matrix contains separate mainland and Staten Island components. At least one selected site in each component is therefore required to serve every modeled tract. This reflects network feasibility rather than a borough quota; disconnected assignments remain forbidden.')
repl('Five baseline counts were','The baseline was evaluated at p = 5, 10, 20, 40, and 80 to examine accessibility across increasingly dense hypothetical facility scenarios. Detailed A/B comparisons focus on p = 5, 20, and 80 as sparse, intermediate, and dense cases. These exploratory counts do not establish how many CDPs NYC should activate.')
repl('Reported solutions come','Reported solutions use 12 starting configurations. The search considers replacing one selected facility with one unselected candidate, accepts an improving feasible replacement, and stops when no improving single replacement remains within numerical tolerance. All 431 candidates and all finite pairs are retained. The resulting solutions are one-swap local optima, not certified global optima; improvements involving multiple simultaneous replacements may remain possible.')
repl('All ten reported solutions passed','All ten reported solutions were independently checked for facility count, reachable assignments, nearest selected facilities, objective calculations, outcome metrics, and one-facility-swap local optimality. These checks verify the saved results and the stated local stopping condition. Initialization details, acceleration, synthetic tests, and reproduction records remain available in repository documentation.')
delete('A separate unpruned')
repl('Coverage is the share','Coverage is the population share represented within 500, 1,000, or 2,000 m. These are descriptive bands, not official NYCEM service standards. A 5-km band is retained only as a long-tail diagnostic for sparse scenarios. Site replacement share is (p minus shared properties) / p.')
anchor=pfind('Coverage is the population share')
insert_after(anchor,'Tract results inherit NTA2020 and NTAName from NYC DCP’s New York City Census Tracts (2020 US Census) export archived October 18, 2026, whose associated metadata identifies edition 26B (May 19, 2026). Membership is retained by GEOID, not assigned by a new spatial join. Each modeled tract has one source NTA; no boundary-mismatch allocation is performed. B − A changes are aggregated by borough and NTAName using E_TOTPOP weights. These summaries remain descriptive. The historical CSV download receipt is unavailable, so the precise export edition cannot be independently certified.')
repl('Aggregate efficiency cost','Distance change is consistently Model B minus Model A, for overall and high-SVI means, individual tracts, and NTA summaries. Negative values indicate shorter modeled distance, positive values longer distance, and zero unchanged distance. Optimization totals with different weights are not compared as common-scale accessibility outcomes. These descriptive comparisons do not establish causal effects or statistical significance.')
repl('Other metrics also reveal','Under Model A, 2-km coverage rises from 22.62% at p = 5 to 57.13% at p = 20 and 93.90% at p = 80. The corresponding weighted P90 distances are about 7,712, 3,549, and 1,804 m. At p = 5, only 65.7% are represented within 5 km, illustrating the sparse-case tail. These changes describe the modeled distance distribution rather than just its mean.')

# Renumber original tables after the inserted screening table.
for p in d.paragraphs:
    if p.style.name=='Caption':
        m=re.match(r'Table ([2-5])\.',p.text)
        if m and p is not cap and p._p is not cap._p and not p.text.startswith('Table 2. Verified'):
            p.text=re.sub(r'^Table [2-5]\.',f'Table {int(m.group(1))+1}.',p.text)
    if 'Figure 3 and Table 4' in p.text:p.text=p.text.replace('Table 4','Table 5')
paired=read('table3_paired_A_B_comparison.csv')
signed=lambda x:f'{float(x):+,.1f}'.replace('-','−')
records=[]
for r in paired:
    records.append([r['p'],f"{float(r['mean_A_m']):,.1f} →\n{float(r['mean_B_m']):,.1f}",f"{float(r['high_SVI_mean_A_m']):,.1f} →\n{float(r['high_SVI_mean_B_m']):,.1f}",signed(float(r['mean_B_m'])-float(r['mean_A_m']))+' / '+signed(float(r['high_SVI_mean_B_m'])-float(r['high_SVI_mean_A_m'])),f"{r['A_only']} of {r['p']}"])
header=['p','Overall mean m\nA → B','High-SVI mean m\nA → B','Change B − A m\nOverall / high SVI','Sites replaced']
update_table(d.tables[2],header,records);savecsv('table3_paired_comparison_rounded.csv',header,records)
repl('Note: Model A uses','Note: A uses population weights; B uses α = 1 during optimization. All changes are B − A: negative means shorter distance. One-decimal displays use full-precision saved results before rounding and do not imply geographic or global-optimization certainty. Source: paired comparison CSV.')
repl('At p = 5, Model B increases','At p = 5, Model B increases overall mean distance by about 1.6 m and high-SVI mean distance by 3.2 m. The unfavorable subgroup result remains important. Model B weights all tracts continuously rather than directly minimizing the mean of the threshold-defined high-SVI population; a lower B-weighted objective need not improve that subgroup metric.')
repl('At p = 20, high-SVI mean','At p = 20, aggregate population-weighted mean accessibility is essentially unchanged in the solutions found, while the high-SVI population experiences an approximately 20 m reduction in mean modeled distance under Model B. The calculated B − A differences are +0.3 m overall and −19.6 m for high SVI. At p = 80 they are +2.1 m and −34.5 m, respectively. Displayed precision does not establish an operational cost of prioritizing vulnerability; heuristic approximation and access assumptions remain relevant.')
coverage=next(r for r in paired if r['p']=='20');records=[]
for band in [500,1000,2000]:
    records.append([f'≤{band:,} m']+[f"{float(coverage[f'{prefix}_within_{band}m_pct_{model}']):.2f}" for prefix,model in [('population','A'),('population','B'),('high_svi_population','A'),('high_svi_population','B')]])
header=['Distance band','All A','All B','High SVI A','High SVI B'];update_table(d.tables[3],header,records);savecsv('table4_main_coverage.csv',header,records)
repl('The p = 20 population-weighted median','The p = 20 population-weighted median decreases from about 1,797 to 1,788 m while P90 rises from about 3,549 to 3,554 m. Thus means, medians, tails, and coverage do not move uniformly. At p = 80, high-SVI 1-km coverage rises from 57.13% to 61.01%, while overall 2-km coverage slightly declines. No single statistic captures the redistribution.')
sens=read('table4_alpha_sensitivity.csv');records=[[r['alpha'],f"{float(r['mean_m']):,.1f}",f"{float(r['high_svi_mean_m']):,.1f}",'0' if float(r['alpha'])==0 else '1'] for r in sens]
header=['α','Overall mean m','High-SVI mean m','Sites differing from A'];update_table(d.tables[5],header,records);savecsv('table6_alpha_sensitivity_rounded.csv',header,records)
repl('Three limitations bound','Three limitations bound interpretation. First, the heuristic solutions have no certified global gap, and near-best sets can differ. An exact MILP pilot did not produce a feasible incumbent or useful bound within its allocated run time. It therefore provides neither a global-optimality benchmark nor evidence of infeasibility (SciPy developers, n.d.). Second, the restricted candidate set, total-acreage screen, origin tolerance, and access proxies limit geographic interpretation. Third, exclusions and missing ranks restrict population coverage. SVI and ACS source uncertainty was not propagated into confidence intervals.')
# Keep exact question, introduction, and literature as supplied.
assert pfind('The research question is:').text==rq
assert [p._p.xml for p in d.paragraphs[:18]]==original_first
text='\n'.join(p.text for p in d.paragraphs)+'\n'+'\n'.join(c.text for t in d.tables for row in t.rows for c in row.cells)
for forbidden in ['endpoint chord','normalized vertical','log₂(p)','weak-transition','A minus B','Subgroup improvement is','approved screen','approved restriction','approved origin','approved node','approved primary']:
    assert forbidden not in text,forbidden
name='DATA_698_Midterm_Paper_REVISED_2026-11-07.docx';d.save(OUT/name)
(OUT/'evidence').mkdir(exist_ok=True)
(OUT/'evidence/paper_revised_text.md').write_text(text,encoding='utf-8')

# Revise the walkthrough as a research narrative while preserving its styling.
d=Document(BACK/'DATA_698_Walkthrough_and_Open_Issues_2026-10-28.docx')
body=d._element.body
for el in list(body):
    if el.tag!=qn('w:sectPr'):body.remove(el)
walk=[]
def add(text,style=None):walk.append(text);return d.add_paragraph(text,style)
add('DATA 698 Research and Code Walkthrough','Title');add('David | Revised November 7, 2026','Subtitle')
add('A ten minute research walkthrough','Heading 1')
segments=[
('1 Research objective  one minute','Compare population-only and vulnerability-sensitive potential CDP placement. Hold the same 2,226 tracts, 431 candidates, pedestrian network, and p within each comparison. Explain the question before showing code.'),
('2 Data construction  one and a half minutes','Show the SVI population/rank inputs, tract geography, and Parks property screen. Use the verified screening table: 2,061 properties → 945 allowed attributes → 629 at least one acre → 431 with validated access proxies. Fourteen geometry repairs preserve property identity. One acre is a researcher-selected size screen, not operational certification. Show src/analysis/midterm_integration.py for the implemented rules.'),
('3 Pedestrian accessibility  one and a half minutes','Explain tract representative points, retained network nodes, and property-crossing proxies. The researcher-selected 250 m tolerance limits origin displacement. Show the matrix concept: rows are tracts, columns are properties, and entries are directed network meters. Mainland and Staten Island are separate; service requires at least one selected site in each. Proxies are not verified entrances.'),
('4 Optimization  one and a half minutes','Show the p-median objective and src/models/pmedian.py. A uses P; B uses P(1 + αS). Multiple starts and feasible one-site replacements seek lower weighted distance, stopping when no improving single replacement remains. All saved results passed independent checks. They are one-swap local optima, not certified global optima.'),
('5 One worked comparison  one and a half minutes','Show the existing p = 20 site maps and selected_facilities.csv files. Nineteen of twenty sites are shared. The Brooklyn replacement is Saratoga Park B079 → Lincoln Terrace / Arthur S. Somers Park B054. Explain how nearest selected assignments produce distances, and why both models are evaluated using actual population.'),
('6 Main findings  one and a half minutes','Use B − A throughout: negative means shorter distance; positive means longer. At p = 20, the aggregate mean is essentially unchanged (+0.3 m), while high-SVI mean distance is about 20 m shorter (−19.6 m). Show local gains and losses; 31 high-SVI tracts worsen. At p = 5 high-SVI mean distance increases about 3.2 m. At p = 20, α = 0.5, 1, and 2 give the same reported selected set.'),
('7 Limitations  one minute','Acknowledge heuristic uncertainty, hypothetical facilities, proxy access, property restrictions, excluded tracts, and deferred population and acreage robustness. High SVI means ≥0.75 on New York State-relative ranks, not NYC’s top quartile or a ratio of commodity need. The p grid and coefficients describe study assumptions, not official service requirements.')]
for title,body in segments:add(title,'Heading 2');add(body)
p=add('Questions and remaining work','Heading 1');p.paragraph_format.page_break_before=True
for title,body in [
('How were NTAs assigned','NTA2020 and NTAName are supplied with the DCP 2020 Census Tracts export and retained by GEOID. The associated metadata identifies edition 26B. No new centroid or overlap join was used. All 2,226 modeled tract memberships were checked; all 211 NTA means were recomputed with E_TOTPOP weights on B − A changes. The old CSV download receipt remains unavailable.'),
('Why does B worsen the high SVI mean at five sites','Continuous vulnerability weights apply across all tracts. The cutoff-defined subgroup mean is a separate evaluation measure, so improving the weighted objective does not guarantee improvement for that subgroup.'),
('What does the tiny aggregate change mean','It describes the saved solutions: aggregate mean access is essentially unchanged. It is not a precisely established operational price for equity or evidence of a small certified global gap.'),
('If asked about numerical validation','The saved records document facility count, finite nearest assignments, objectives, metrics, and complete one-swap checks. Advanced initialization, seeds, matrix integrity records, synthetic tests, and the unsuccessful exact pilot remain available for follow-up rather than taking demonstration time.'),
('Before submission','The document uses David from the proposal; add a full name or instructor information if needed. Review the draft in your own voice. No numerical discrepancy or methodological error requiring optimization was found in this scoped audit.'),
('Work for the final project','Revisit four origin/access holds (11,576 residents), Sea Gate (5,269), eleven missing-rank tracts (10,895), the unmatched row with unknown population, and 198 eligible no-proxy properties. The 2020–2024 ACS population comparison, broader acreage and access-policy tests, operational suitability, and stronger global solution assessment remain deferred.')]:add(title,'Heading 2');add(body)
add('Keep the October 28 scientific outputs and historical decisions intact. The revised paper uses sparse, intermediate, and dense scenarios for explanation; it does not rewrite how those cases were historically selected.')
d.save(OUT/'DATA_698_Walkthrough_REVISED_2026-11-07.docx')
(OUT/'DATA_698_Walkthrough_REVISED_2026-11-07.md').write_text('\n\n'.join(walk),encoding='utf-8')
print(json.dumps({'out':str(OUT),'tables':6,'intro_and_literature_preserved':True,'sign':'B minus A','figures_regenerated':False},indent=2))
