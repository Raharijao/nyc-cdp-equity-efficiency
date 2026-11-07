from pathlib import Path
import csv, json, math, hashlib, zipfile, io, shutil
import numpy as np
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT=Path(__file__).resolve().parent
SRC=Path(r'C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency')
BASE=SRC/'outputs/modeling_2026-10-28'
OUT=ROOT/'Midterm_Deliverables'
QA=ROOT/'work/midterm_qa'
OUT.mkdir(exist_ok=True); QA.mkdir(parents=True,exist_ok=True)

def rows(name):
    with (BASE/'tables'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
paired=rows('table3_paired_A_B_comparison.csv')
baseline=rows('table2_exploratory_p.csv')
sens=rows('table4_alpha_sensitivity.csv')

# Read and check the saved solutions. This reconstructs outcomes, not optimization.
audit=[]
with zipfile.ZipFile(SRC/'outputs/approved_midterm_matrix_2026-10-25.zip') as z:
    member=next(n for n in z.namelist() if n.endswith('/preliminary_walking_distance_m.npz'))
    raw=z.read(member)
    assert hashlib.sha256(raw).hexdigest()=='c49693f7130f5b5d036b0606a590aa1b1939a38bcda0f1b379bfc36496200729'
    with np.load(io.BytesIO(raw),allow_pickle=False) as nz:
        D=nz['distance_m']; geo=nz['GEOID']; ids=nz['GISPROPNUM']
assert D.shape==(2226,431) and np.isfinite(D).sum()==827895
for folder in sorted((BASE/'runs').iterdir()):
    if not (folder/'result.json').exists():continue
    result=json.loads((folder/'result.json').read_text())
    with (folder/'tract_assignments.csv').open(newline='',encoding='utf-8-sig') as f: a=list(csv.DictReader(f))
    assert [r['GEOID'] for r in a]==geo.tolist()
    selected=[int(np.where(ids==j)[0][0]) for j in result['selected_ids']]
    dd=np.min(D[:,selected],axis=1)
    P=np.array([float(r['E_TOTPOP']) for r in a]); S=np.array([float(r['RPL_THEMES']) for r in a])
    assert len(selected)==result['p'] and len(set(selected))==result['p']
    assert np.isfinite(dd).all() and np.allclose(dd,[float(r['distance_m']) for r in a],rtol=0,atol=1e-6)
    assert P.sum()==8594727 and P[S>=.75].sum()==4101777
    mean=float(P@dd/P.sum()); high=float(P[S>=.75]@dd[S>=.75]/P[S>=.75].sum())
    assert math.isclose(mean,result['mean_m'],rel_tol=1e-12)
    assert math.isclose(high,result['high_svi_mean_m'],rel_tol=1e-12)
    assert math.isclose(float((P*(1+result['alpha']*S))@dd),result['objective_person_m'],rel_tol=1e-12)
    audit.append(dict(run=folder.name,p=result['p'],mean_m=mean,high_svi_mean_m=high,status='PASS'))
assert len(audit)==10
ch=rows('tract_changes_p020.csv')
assert sum(r['high_svi']=='True' and r['change']=='WORSE' for r in ch)==31
for r in paired:
    assert math.isclose(float(r['mean_B_m'])-float(r['mean_A_m']),float(r['efficiency_cost_m']),abs_tol=1e-9)
    assert math.isclose(float(r['high_SVI_mean_A_m'])-float(r['high_SVI_mean_B_m']),float(r['high_SVI_improvement_m']),abs_tol=1e-9)
(QA/'numeric_audit.json').write_text(json.dumps({'matrix_checksum_verified':True,'runs':audit,'high_svi_tracts_worsened_p20':31},indent=2))

def newdoc():
    d=Document(); s=d.sections[0]
    for st in d.styles:
        for b in list(st.element.findall('.//' + qn('w:pBdr'))):b.getparent().remove(b)
        for fonts in st.element.findall('.//' + qn('w:rFonts')):
            for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
                fonts.attrib.pop(qn('w:'+key),None)
    s.page_width=Inches(8.5); s.page_height=Inches(11)
    s.top_margin=s.bottom_margin=Inches(.85); s.left_margin=s.right_margin=Inches(1)
    s.footer_distance=Inches(.35)
    normal=d.styles['Normal']; normal.font.name='Times New Roman'; normal.font.size=Pt(12)
    normal.font.color.rgb=RGBColor(0,0,0)
    normal.paragraph_format.line_spacing=1.05; normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.widow_control=True
    for n,size in [('Title',17),('Subtitle',12),('Heading 1',14),('Heading 2',12),('Caption',12)]:
        st=d.styles[n]; st.font.name='Times New Roman'; st.font.size=Pt(size); st.font.color.rgb=RGBColor(0,0,0)
        st.paragraph_format.space_before=Pt(9 if n.startswith('Heading') else 0)
        st.paragraph_format.space_after=Pt(7)
    d.styles['Title'].font.bold=True
    d.styles['Heading 1'].font.bold=True; d.styles['Heading 2'].font.bold=True
    d.styles['Caption'].font.italic=False;d.styles['Caption'].font.bold=False
    d.styles['Caption'].paragraph_format.line_spacing=1
    d.styles['Subtitle'].font.italic=False
    foot=s.footer.paragraphs[0]; foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); foot._p.append(fld)
    d.core_properties.author='David'; d.core_properties.title='Efficiency and Equity in Potential Commodity Distribution Point Placement in New York City'
    d.core_properties.subject='DATA 698 midterm research paper'
    return d

d=newdoc(); source=[];next_break=False
def p(text,style=None):
    global next_break
    source.append(text);pp=d.add_paragraph(text,style)
    if next_break:pp.paragraph_format.page_break_before=True;next_break=False
    return pp
def h(text):p(text,'Heading 1')
def h2(text):p(text,'Heading 2')
def page():
    global next_break
    next_break=True;source.append('\n--- PAGE BREAK ---\n')
def caption(text):
    pp=p(text,'Caption');pp.paragraph_format.space_before=Pt(5);pp.paragraph_format.space_after=Pt(7)
    return pp
def table(headers,data,widths):
    t=d.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    for c,txt in zip(t.rows[0].cells,headers):c.text=txt
    rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
    for row in data:
        for c,txt in zip(t.add_row().cells,row):c.text=str(txt)
    for ri,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
        for ci,c in enumerate(row.cells):
            c.width=Inches(widths[ci]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pr=c._tc.get_or_add_tcPr()
            borders=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
            pr.append(borders)
            mar=OxmlElement('w:tcMar')
            for side,n in [('top','55'),('bottom','55'),('left','75'),('right','75')]:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),n);e.set(qn('w:type'),'dxa');mar.append(e)
            pr.append(mar)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E6E6E6');pr.append(shade)
            for pp in c.paragraphs:
                pp.paragraph_format.space_after=Pt(0);pp.paragraph_format.line_spacing=1
                if ci>0:pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
                for rr in pp.runs:rr.font.size=Pt(12);rr.bold=ri==0
    source.append(' | '.join(headers));source.extend(' | '.join(map(str,r)) for r in data)
    return t
def fig(rel,width,alt):
    pp=d.add_paragraph();pp.paragraph_format.space_after=Pt(0);pp.paragraph_format.keep_with_next=True;pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    rr=pp.add_run();sh=rr.add_picture(str(BASE/rel),width=Inches(width))
    sh._inline.docPr.set('descr',alt);source.append('[Figure: '+rel+']')
def equation(text):
    pp=d.add_paragraph();pp.paragraph_format.space_after=Pt(7);pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    om=OxmlElement('m:oMath');mr=OxmlElement('m:r');mt=OxmlElement('m:t');mt.text=text;mr.append(mt);om.append(mr);pp._p.append(om);source.append(text)

# Page 1
p('Efficiency and Equity in Potential Commodity Distribution Point Placement in New York City','Title')
p('David\nDATA 698 Senior Research Project\nMidterm Paper | October 28, 2026','Subtitle')
h('1 Introduction')
p('The placement of emergency commodity pickup sites determines part of the travel burden residents face when normal supply chains fail. This study compares two ways of prioritizing that burden in New York City: minimizing population-weighted pedestrian distance and adding census-tract social vulnerability to the population weights. Across the completed scenarios, vulnerability weighting changes some potential sites at small aggregate distance costs. Benefits for the high-vulnerability subgroup depend on facility count, however, and average improvements coexist with substantial local losses.')
p('Commodity Distribution Points (CDPs) provide life-sustaining goods directly to the public following an emergency. NYC Emergency Management (NYCEM, 2015) documented an exercise with NYC Parks at Kaiser Park and Utopia Playground and described pedestrian and vehicle distribution formats. A 2026 distribution-program job posting also identifies accessibility and vulnerable residents as planning concerns (NYCEM, 2026). These sources motivate a resident-facing accessibility analysis; they do not establish the current locations or readiness of the research candidates examined here.')
p('The research question is: “Using publicly available NYC data, how does incorporating census-tract social vulnerability into facility-location models change the recommended placement of potential Commodity Distribution Points and the tradeoff between overall accessibility and access for socially vulnerable communities?”')
p('The comparison holds the modeled tracts, population estimates, candidate properties, pedestrian network, and facility counts constant. Only demand weights change between Model A and Model B. The analysis covers 2,226 tracts and 8,594,727 residents in the five boroughs, using 431 routable Parks-derived properties. It evaluates hypothetical public pickup locations rather than NYCEM’s actual distribution network. Distances represent network access from tract origin nodes to computationally validated property-crossing proxies, measured in meters.')
p('The contribution is a controlled NYC application of established location-allocation methods. Ten scientific specifications have been completed, and all reported solutions passed independent feasibility, assignment, objective, and one-facility-swap checks. They remain multi-start heuristic solutions without global optimality certificates. The preliminary findings therefore describe the configurations identified and their distributional consequences, while reserving operational recommendations and stronger solution-quality claims for further research.')

# Page 2
page();h('2 Literature and analytical expectations')
p('Median-location models provide an established framework for distributing facilities over a demand network. Hakimi (1965) generalized the weighted graph median to multiple centers, providing an early foundation for the p-median problem. In the present application, p is the number of hypothetical CDPs and tract population measures demand. A population-weighted distance objective values a given distance reduction more when it affects more residents. This defines aggregate efficiency within the model; it does not determine whose travel burden should receive extra priority.')
p('Marcelin et al. (2016) linked p-median optimization and GIS to compare hurricane-relief accessibility for older adults and the general population in Leon County, Florida. Their results showed that changing the demographic representation of demand can alter facility layouts and access burdens. That precedent supports examining population composition rather than assuming that the configuration preferred for total population adequately serves each subgroup. Its Florida case and travel measures do not supply effect sizes, site counts, or walking standards for New York City.')
p('Social vulnerability supplies a separate rationale for prioritization. Flanagan et al. (2011) developed a tract-level index for emergency management and considered its application to Hurricane Katrina. Their work connects socioeconomic and demographic conditions with unequal ability to anticipate, withstand, and recover from hazards. Using such an index in siting analysis makes the priority explicit, but an area score cannot identify the needs or mobility of every individual resident. The original index and later CDC releases also differ in variables and construction; this project uses the documented 2022 release.')
p('Alem et al. (2021) incorporated a Social Vulnerability Index into a humanitarian supply-chain optimization model addressing location, capacity, prepositioning, procurement, and relief flows in Brazil. Their study supports the broader idea of directing scarce resources toward more vulnerable communities. It does not validate the particular CDC measure or linear multiplier used here. The present uncapacitated access model is narrower: it changes relative distance priorities without estimating commodity requirements, supply flows, or service capacity.')
p('These studies motivate three empirical questions. Does vulnerability weighting change selected properties? Does it improve the mean modeled distance of a predefined high-SVI subgroup, and at what aggregate population cost? Does that relationship depend on the number of available facilities? The proposal anticipated potential subgroup benefits, but the completed comparisons must evaluate that expectation rather than presume it. In particular, continuous vulnerability weighting across all tracts need not optimize the mean of a subgroup defined by a cutoff.')
p('The original contribution is consequently the NYC comparison over a common, auditable input universe, together with tract-level and geographic interpretation. No new location model or vulnerability index is proposed. Equity is operationalized as additional priority in the objective and evaluated through several outcomes; it is not established by a single average, by a changed park, or by a lower differently weighted objective.')

# Page 3
page();h('3 Data and modeled population')
p('The study is a spatial planning analysis using 2020-based census tracts across all five boroughs. Tract geography comes from NYC Department of City Planning (NYC DCP, n.d.). Records are integrated using string-valued 11-digit tract identifiers so that geographic keys remain consistent. Population is E_TOTPOP from the 2022 CDC/ATSDR SVI database, based on 2018–2022 ACS estimates. The overall RPL_THEMES measure is a New York State-relative percentile rank, with larger values indicating greater relative vulnerability (CDC/ATSDR, 2024).')
caption('Table 1. Frozen midterm universe and population exclusions')
table(['Measure','Count'],[
('Master tract rows','2,325'),('Modeled tracts / residents','2,226 / 8,594,727'),('High-SVI tracts / residents','963 / 4,101,777'),('Eligible / routable Parks properties','629 / 431'),('Eligible properties lacking a validated proxy','198'),('Distance matrix dimensions','2,226 × 431'),('Finite / forbidden disconnected pairs','827,895 / 131,511'),('Excluded rows / known excluded residents','99 / 27,740'),('Origin-envelope exclusions: tracts / residents','3 / 5,685'),('Local access-gap exclusion: tracts / residents','1 / 5,891'),('Sea Gate hold: tracts / residents','1 / 5,269'),('Missing SVI rank: tracts / residents','11 / 10,895'),('Zero population: tracts / residents','82 / 0'),('Unmatched row / population','1 / Unknown')],[4.35,2.15])
p('Source: Author’s analysis of the frozen October 25 matrix package and October 28 modeling tables. Exclusion categories are mutually exclusive. The four origin/access holds account for 11,576 residents; Sea Gate is separate.')
p('High SVI is defined for evaluation as RPL_THEMES ≥ 0.75. This includes 963 tracts and 4,101,777 residents, or 47.72% of the modeled population. It does not designate the top quarter of NYC tracts or residents. The 0.75 cutoff is a research convention, and neither the rank nor the multiplier estimates a ratio of emergency need.')
p('All 2,325 master rows remain preserved. The common comparison excludes 99 rows, representing 27,740 known residents plus one unmatched row of unknown population. Eleven populated tracts lack usable vulnerability ranks and are excluded from both models without imputation. The modeled total therefore represents the defined cohort rather than every NYC resident.')

# Page 4
page();h('4 Candidate sites and pedestrian representation')
p('Potential sites are researcher-constructed properties from NYC Parks Properties Map (NYC Parks, n.d.). Each GISPROPNUM identifies one preliminary property. The approved screen combines property category and jurisdiction rules with a primary threshold of at least one acre of total property area. Fourteen reviewed geometry repairs were accepted in derived analysis geometry while original sources were preserved. The screen yields 629 attribute-eligible properties; 431 have validated pedestrian-crossing proxies and enter the distance matrix. The other 198 remain excluded from routable candidate choice.')
p('One acre of total property area does not establish one acre of usable distribution space. Property records do not certify loading access, accessible paths, staffing areas, storage, utilities, or suitability during a particular disaster. The candidate universe is reproducible but restricted, and the absence of a validated proxy may reflect network or representation gaps. Walk-to-a-Park service-area polygons were not treated as entrance points.')
p('Routing uses the archived October 18, 2026 OpenStreetMap pedestrian network and its approved restriction view. OpenStreetMap is a contributed database licensed under the Open Database License (OpenStreetMap contributors, n.d.). Explicit pedestrian prohibitions and clearly private access without an applicable same-source pedestrian override were removed. The approved primary policy retains specified conditional or flagged access and some gates without explicit prohibitions; those records are not field confirmation of public access. Directed network costs and frozen edge lengths were retained.')
p('Demand origins were selected independently of candidate reachability. The rule begins with a point on the largest tract polygon and selects an acceptable retained network node inside that polygon within 250 m, subject to the documented origin review. Eight individually reviewed alternatives were accepted. Three remaining origin-envelope cases exceed that displacement limit; one additional tract remains on a local path component without screened validated candidate access. These four holds and the separate Sea Gate hold are methodological exclusions, not findings that their residents are physically unreachable.')
p('For each property, routing minimizes directed pedestrian-network distance over all its validated OSM boundary-crossing proxies. An interior-edge crossing uses a permitted approach endpoint and a proportional source-edge offset. The matrix begins at an approved origin node; point-to-node displacement is audited separately and is not added as an assumed walkable connector. Crossings are computational access proxies rather than officially verified entrances. One proxy per property is displayed on maps only for clarity.')
p('The matrix contains 827,895 finite pairs and 131,511 disconnected pairs. Median tract distance to the nearest eligible routable candidate is 565.67 m, and the maximum is 6,681.43 m; these describe the full candidate universe before a fixed-p selection. Costs measure network distance rather than observed walking time, doorstep travel, emergency response, or deliveries. They omit disaster damage, temporary closures, and movement within distribution sites.')

# Page 5
page();h('5 Location models and experimental design')
p('Let i index modeled tracts, j index candidate properties, Pᵢ denote E_TOTPOP, Sᵢ denote RPL_THEMES, and dᵢⱼ denote directed network distance in meters. Let E contain only finite tract–property pairs. Binary yⱼ indicates an open facility, and xᵢⱼ indicates an assignment. The common uncapacitated formulation is:')
equation('minimize  Σ(i,j)∈E  wᵢ dᵢⱼ xᵢⱼ')
equation('Σⱼ yⱼ = p;     Σj:(i,j)∈E xᵢⱼ = 1  for every i')
equation('0 ≤ xᵢⱼ ≤ yⱼ  for (i,j)∈E;     yⱼ ∈ {0,1}')
p('Continuous assignment variables suffice for the benchmark formulation because facilities are uncapacitated and equally capable. For fixed selected sites, assigning each tract to its nearest reachable selected property minimizes its contribution; reported assignments use one property per tract. Exact distance ties are resolved by ascending GISPROPNUM. No assignment variable is created for a disconnected pair, and infinity is never replaced by a fabricated large cost.')
equation('Model A:  wᵢ = Pᵢ       Model B:  wᵢ = Pᵢ(1 + αSᵢ)')
p('Model A minimizes population-weighted distance. Model B changes only relative demand priority. The main coefficient α = 1 gives per-resident multipliers from 1 to 2; sensitivity coefficients 0.5 and 2 give ranges of 1–1.5 and 1–3. These are transparent researcher assumptions rather than empirically calibrated need ratios. At α = 0, weights reproduce Model A exactly, so that case reuses the baseline.')
p('The finite-pair structure has two separate demand-bearing blocks: 2,105 mainland tracts with 391 candidates and 121 Staten Island tracts with 40 candidates. Within each block every modeled origin reaches every candidate. Selecting at least one facility in each is necessary and sufficient for full reachable assignment. This is a feasibility consequence of the network, not a borough quota. No new connection is introduced to join the blocks.')
p('Five baseline counts were tested: p = 5, 10, 20, 40, and 80. The endpoints and an interior transition were selected for matched A/B comparisons before examining Model B. The interior rule maximizes normalized vertical distance below the endpoint chord on a log₂(p) versus baseline mean-distance plot; its largest value occurs at p = 20. A weak-transition fallback to 20 was documented but was unnecessary. This descriptive rule selects a case for detailed mapping, not an operational facility requirement.')
p('The design contains ten unique completed scientific specifications: five A baselines, three primary B comparisons at p = 5, 20, and 80, and two additional coefficient sensitivities at p = 20. The reused pilot and α = 0 baseline do not create additional scientific runs.')

# Page 6
page();h('6 Computation validation and evaluation')
p('Reported solutions come from a 12-start heuristic combining deterministic greedy, randomized feasible, and randomized-start greedy initializations. Model B also starts from the corresponding A selection. Accelerated local search evaluates all one-facility replacements using nearest and second-nearest distances, accepts the best improving feasible swap, and stops when none improves the objective beyond numerical tolerance. Every search retains all 431 candidates and all finite network pairs. The base seed is 6982026, with restart seeds and outcomes saved separately.')
p('All ten reported solutions passed independent checks of exactly-p selection, finite reachable service for all 2,226 modeled tracts, nearest assignments, objective values, and outcome statistics. A separate NumPy implementation enumerated each final one-swap neighborhood. For example, the p = 20 checks examined 8,220 replacements per solution. Synthetic disconnected examples were also checked against exhaustive enumeration. These checks validate computation and one-swap local optimality; they do not certify a global optimum or rule out improvements requiring several simultaneous replacements.')
p('A separate unpruned p = 20 mixed-integer linear programming benchmark used SciPy–HiGHS with 431 binary facility variables and 827,895 continuous assignment variables. Its 60-second solver budget and 0.1% gap target produced a time-limit status without a feasible incumbent or usable bound; total elapsed time was 67.28 seconds. SciPy distinguishes time limits from infeasibility (SciPy developers, n.d.). The benchmark did not generate the reported heuristic solutions and supplies no certified optimality gap. It also does not establish infeasibility.')
p('Both models are evaluated using actual population Pᵢ, rather than Model B’s modified optimization weights. If aᵢ is the nearest selected distance, overall mean distance is ΣᵢPᵢaᵢ / ΣᵢPᵢ. The high-SVI mean applies the same formula to Sᵢ ≥ 0.75. Weighted median and P90 are the smallest ordered distances at which cumulative population reaches 50% and 90%. Every resident inherits the tract’s modeled origin distance; these distributions are not observed individual journeys.')
p('Coverage is the share of population represented at distances no greater than 500, 1,000, 2,000, or 5,000 m. The first three describe local access; 5 km diagnoses the long tail in sparse scenarios. None is an official CDP standard. Site replacement share is (p minus shared properties) / p. Tract change is Model B minus Model A distance, so negative values indicate shorter modeled access. Neighborhood Tabulation Area (NTA) summaries weight those tract changes by population and remain descriptive reporting aggregates.')
p('Aggregate efficiency cost is the difference in ordinary mean distance, B minus A. Subgroup improvement is the high-SVI mean difference, A minus B. Positive values therefore mean a cost in the first measure and an improvement in the second. Differently weighted optimization totals are not compared as common-scale access outcomes. These are descriptive computational comparisons without p-values or causal estimates, and small differences must be interpreted alongside unresolved heuristic approximation uncertainty.')

# Page 7
page();h('7 Preliminary results across facility counts')
p('Model A’s population-weighted mean falls monotonically across the tested counts: 4,316.22 m at p = 5; 3,001.30 m at 10; 1,972.95 m at 20; 1,419.92 m at 40; and 1,029.27 m at 80. The endpoint reduction is 76.15%. Figure 1 shows that the early count increases yield much larger mean reductions per added facility than the later increases.')
fig('figures/figure1_accessibility_vs_p.png',6.5,'Baseline mean distance declines as facility count increases, with diminishing mean reduction per added facility. Counts 5, 20 and 80 are highlighted.')
caption('Figure 1. Model A accessibility and marginal reductions. Left: ordinary population-weighted mean pedestrian distance in kilometers. Right: mean-distance reduction in meters per added facility over each interval. Orange rings mark the A/B comparison counts. All points are the best validated 12-start heuristic solutions identified, not a certified global frontier. Source: Author’s analysis, October 28 outputs.')
p('The mean reduction per additional facility is 262.98 m between 5 and 10 sites, 102.83 m between 10 and 20, 27.65 m between 20 and 40, and 9.77 m between 40 and 80. These unequal intervals make the per-facility measure more informative than the total change alone. The pattern supports diminishing marginal accessibility returns within the tested scenarios; it does not identify a uniquely preferred count without budget, capacity, or service requirements.')
p('Other metrics also reveal substantial differences between sparse and denser configurations. Under Model A, 22.62% of modeled residents fall within 2 km at p = 5, compared with 57.13% at p = 20 and 93.90% at p = 80. The respective weighted P90 distances are 7,712.05, 3,548.93, and 1,804.26 m. Even the denser scenario therefore represents more than a change in the average: it shortens much of the modeled distribution.')
p('Tail diagnostics remain necessary. The worst-served tract at p = 20 is Staten Island GEOID 36085024402, with 5,000 residents and SVI 0.1488, assigned 9,403.77 m to property R017 in both models. At p = 80, maximum distance remains 6,681.43 m in both. These are verified distances in the candidate-network model, not evidence that the neighborhoods lack every real-world relief option.')

# Page 8
page();h('8 Population and vulnerability comparisons')
caption('Table 2. Primary paired comparisons using ordinary population weights')
table(['p','Overall mean m\nA → B','High-SVI mean m\nA → B','Change m\nOverall / high SVI','Sites replaced'],[
('5','4,316.22 →\n4,317.84','4,161.34 →\n4,164.57','+1.62 / +3.23','1 of 5'),
('20','1,972.95 →\n1,973.26','1,758.82 →\n1,739.20','+0.31 / −19.62','1 of 20'),
('80','1,029.27 →\n1,031.41','942.55 →\n908.09','+2.14 / −34.47','5 of 80')],[.35,1.5,1.5,1.9,1.25])
p('Note: Model A uses population weights; Model B uses α = 1 during optimization. Changes in this table are B minus A for both means, so a negative subgroup change means improvement. Values use full-precision calculations before rounding. Source: Author’s paired comparison CSV.')
p('At p = 5, Model B increases overall mean distance by 1.62 m (0.038%) and high-SVI mean distance by 3.23 m (0.078%). The subgroup result contradicts a universal-benefit interpretation. Model B weights all tracts continuously and does not directly minimize the mean of the threshold-defined high-SVI population. Its own weighted objective can improve while that subgroup mean worsens.')
p('At p = 20, high-SVI mean distance decreases 19.62 m (1.12%), while overall mean increases 0.31 m (0.016%). At p = 80, the high-SVI reduction is 34.47 m (3.66%) and the aggregate increase is 2.14 m (0.208%). These observed costs are small. In particular, the 0.31 m difference is not a precisely certified minimum price for equity because the global optimization gaps remain unknown.')
caption('Table 3. Population coverage at p = 20 in percent')
table(['Distance band','All A','All B','High SVI A','High SVI B'],[
('≤500 m','8.72','8.86','10.06','10.42'),('≤1,000 m','23.55','23.70','24.49','25.52'),('≤2,000 m','57.13','57.36','63.76','65.07'),('≤5,000 m','97.70','97.70','99.41','99.41')],[1.7,1.05,1.05,1.35,1.35])
p('Source: Author’s analysis. Bands are descriptive, and high SVI uses New York State RPL_THEMES ≥ 0.75. At 2 km the increase is 0.23 percentage points overall and 1.31 points for high-SVI residents.')
p('The p = 20 population-weighted median decreases from 1,797.21 to 1,788.22 m while P90 rises from 3,548.93 to 3,553.63 m. Thus the mean, median, tail, and coverage summaries do not move uniformly. At p = 80, for example, high-SVI 1-km coverage increases 57.13% to 61.01%, while overall 2-km coverage slightly declines. No single statistic captures the distributional tradeoff.')

# Page 9
page();h('9 Site changes and local redistribution')
p('At p = 20, the solutions share 19 properties. Model A selects Saratoga Park (B079), while Model B instead selects Lincoln Terrace / Arthur S. Somers Park (B054), both in Brooklyn. One potential CDP is replaced, or 5% of the selected set. Figure 2 situates that swap within the otherwise shared five-borough configuration.')
fig('maps/figure2_selected_facilities.png',6.5,'Matched city maps at p 20. Nineteen sites are shared. Saratoga Park B079 is selected only by A; Lincoln Terrace B054 is selected only by B.')
caption('Figure 2. Potential CDP properties at p = 20. Left: population-only Model A. Right: Model B with α = 1. Circles identify shared properties; triangles identify the differing Brooklyn properties. One validated crossing proxy per property is displayed, while routing uses all validated proxies. Gray tracts are excluded. Scale bars are kilometers; working coordinates are EPSG:32618. Sources: Author’s analysis of NYC DCP, NYC Parks, and © OpenStreetMap contributors data. Sites are hypothetical and access points are not verified entrances.')
p('The geographic consequences exceed the very small citywide mean change. Across all modeled residents, 2.72% have shorter distances, 2.97% longer distances, and 94.31% unchanged distances. Among high-SVI residents the corresponding shares are 4.49%, 3.00%, and 92.52%; rounding may prevent percentages summing exactly to 100. Thirty-one high-SVI tracts worsen. Most residents are unaffected, and gains are not shared by every tract receiving additional vulnerability priority.')
p('Because the models have no capacity constraints, these changes arise through site selection and nearest-property assignment rather than congestion relief or increased throughput. The site swap describes the best sets found under the searches performed; it is not an instruction to move an actual NYCEM facility.')

# Page 10
page();h('10 Geographic winners and losers')
fig('maps/figure3_tract_distance_changes.png',4.15,'City tract change map at p 20 alpha 1. Blue reductions cluster south of red increases in Brooklyn. Gray tracts are excluded and outlined tracts have high state-relative SVI.')
caption('Figure 3. Tract distance change at p = 20 and α = 1, in meters. Model B minus A is negative for shorter access (blue) and positive for longer access (red). Thin outlines identify high-SVI tracts; gray denotes exclusions. Source: Author’s analysis of NYC DCP, NYC Parks, and © OpenStreetMap contributors data. Distances are origin-node-to-crossing-proxy costs.')
caption('Table 4. Selected NTA summaries of the p = 20 redistribution')
table(['Neighborhood Tabulation Area','Mean B − A m'],[
('East Flatbush-Remsen Village','−1,361.8'),('East Flatbush-Rugby','−1,191.5'),('Crown Heights (South)','−881.0'),('Bushwick (East)','+1,999.0'),('Bedford-Stuyvesant (East)','+801.4'),('Ocean Hill','+550.4')],[4.8,1.7])
p('Source: Author’s descriptive NTA summary. Values are population-weighted changes among modeled tracts, not changes for every resident or an alternative optimization unit.')
p('Mapped gains around East Flatbush and southern Crown Heights coexist with losses farther north. Large local changes offset in the citywide mean; the patterns are descriptive rather than causal.')

# Page 11
page();h('11 Sensitivity discussion and final project work')
caption('Table 5. Weight sensitivity at p = 20')
table(['α','Overall mean m','High-SVI mean m','Sites differing from A'],[
('0','1,972.95','1,758.82','0'),('0.5','1,973.26','1,739.20','1'),('1','1,973.26','1,739.20','1'),('2','1,973.26','1,739.20','1')],[.55,1.8,1.8,2.35])
p('Source: Author’s sensitivity CSV and saved selected sets. α = 0 reuses A. All three tested positive coefficients identify the same best set; this is limited empirical stability across these searches, not proof of stability for every weight or global optimum.')
p('The research question has a conditional answer. Adding tract vulnerability priority changes potential site selection and redistributes accessibility, with lower high-SVI mean distances at p = 20 and 80 and a slight increase at p = 5. Aggregate costs are small in the reported solutions, but a citywide average obscures who gains and loses. The proposal’s expectation of subgroup benefits is supported in two tested comparisons and contradicted in the sparse case. The effect therefore depends on the facility budget and the evaluation measure.')
p('These results support explicit discussion of planning priorities rather than a claim that weighting alone achieves equitable access. A continuous objective trades burdens across tracts and may worsen access for some high-SVI communities. Site overlap, coverage, and the spatial change map supply information that an objective total omits. The analysis identifies a practical tension for further study: whether benefits for some vulnerable populations justify losses elsewhere under a restricted candidate supply.')
p('Three limitations bound interpretation. First, the 12-start heuristic establishes feasible one-swap local solutions without a global gap; near-best configurations can differ, particularly at p = 80. Approximation uncertainty limits precision when aggregate changes are tiny. Second, the candidate screen excludes 198 no-proxy properties and uses total acreage without verifying usable space. Origins and crossings approximate access, and retained flagged restrictions may affect results. Third, excluded tracts and missing ranks restrict population coverage. Tract-level SVI and ACS population estimates contain source uncertainty, which was not propagated into confidence intervals.')
p('The model also treats all facilities as equally capable and uncapacitated. It does not represent staffing, inventories, truck logistics, opening decisions, queues, disaster traffic, hazard damage, or real-time relief. A long normal-network pedestrian distance does not predict an individual’s travel time or an operational response outcome. No location is designated or certified by this analysis.')
p('Final-project priorities are to revisit the four origin/access holds and Sea Gate, investigate missing ranks and no-proxy properties, and strengthen solution-quality assessment while preserving the baseline. Population robustness using 2020–2024 ACS and broader spatial and access-policy sensitivities remain deferred. Expanded inputs should be versioned; stronger siting guidance requires further checks and operational evidence.')

# Page 12
page();h('References')
refs=[
('Alem, D., Bonilla-Londono, H. F., Barbosa-Povoa, A. P., Relvas, S., Ferreira, D., & Moreno, A. (2021). Building disaster preparedness and response capacity in humanitarian supply chains using the Social Vulnerability Index. European Journal of Operational Research, 292(1), 250–275.','https://doi.org/10.1016/j.ejor.2020.10.016'),
('Centers for Disease Control and Prevention / Agency for Toxic Substances and Disease Registry. (2024). CDC/ATSDR Social Vulnerability Index 2022 documentation [Technical documentation and data dictionary].','https://www.atsdr.cdc.gov/place-health/media/pdfs/2025/01/SVI2022Documentation.pdf'),
('Flanagan, B. E., Gregory, E. W., Hallisey, E. J., Heitgerd, J. L., & Lewis, B. (2011). A social vulnerability index for disaster management. Journal of Homeland Security and Emergency Management, 8(1), Article 3.','https://doi.org/10.2202/1547-7355.1792'),
('Hakimi, S. L. (1965). Optimum distribution of switching centers in a communication network and some related graph theoretic problems. Operations Research, 13(3), 462–475.','https://doi.org/10.1287/opre.13.3.462'),
('Marcelin, J. M., Horner, M. W., Ozguven, E. E., & Kocatepe, A. (2016). How does accessibility to post-disaster relief compare between the aging and the general population? A spatial network optimization analysis of hurricane relief facility locations. International Journal of Disaster Risk Reduction, 15, 61–72.','https://doi.org/10.1016/j.ijdrr.2015.12.006'),
('New York City Department of City Planning. (n.d.). 2020 Census Tracts [Data set]. NYC Open Data.','https://data.cityofnewyork.us/City-Government/2020-Census-Tracts/63ge-mke6'),
('New York City Department of Parks & Recreation. (n.d.). Parks Properties Map [Data set]. NYC Open Data.','https://data.cityofnewyork.us/Recreation/Parks-Properties-Map/krz2-j7bn'),
('New York City Emergency Management. (2015, April 28). NYC Emergency Management conducts exercise to test City’s commodity distribution plan.','https://www.nyc.gov/site/em/about/press-releases/20150428_pr-nycem-hosts-commodity-distribution-point-exercise.page'),
('New York City Emergency Management. (2026, August 20). Distribution program manager [Job posting]. City of New York Jobs.','https://cityjobs.nyc.gov/job/distribution-program-manager-in-brooklyn-jid-46667'),
('OpenStreetMap contributors. (n.d.). OpenStreetMap [Data set]. Copyright and license. Network snapshot used in this study: October 18, 2026.','https://www.openstreetmap.org/copyright'),
('SciPy developers. (n.d.). scipy.optimize.milp. SciPy v1.15.2 manual.','https://docs.scipy.org/doc/scipy-1.15.2/reference/generated/scipy.optimize.milp.html')]
def link(pp,label,url):
    hyp=OxmlElement('w:hyperlink');hyp.set(qn('r:id'),pp.part.relate_to(url,RT.HYPERLINK,is_external=True))
    rr=OxmlElement('w:r');pr=OxmlElement('w:rPr');font=OxmlElement('w:rFonts');font.set(qn('w:ascii'),'Times New Roman');font.set(qn('w:hAnsi'),'Times New Roman');pr.append(font)
    sz=OxmlElement('w:sz');sz.set(qn('w:val'),'24');pr.append(sz);rr.append(pr);tt=OxmlElement('w:t');tt.text=label;rr.append(tt);hyp.append(rr);pp._p.append(hyp)
for txt,url in refs:
    pp=p(txt+' ');pp.paragraph_format.line_spacing=1;pp.paragraph_format.space_after=Pt(6)
    pp.paragraph_format.left_indent=Inches(.25);pp.paragraph_format.first_line_indent=Inches(-.25)
    # Short, descriptive live links avoid long URL lines while retaining source access.
    label=url.replace('https://doi.org/','doi: ') if 'doi.org' in url else 'Source'
    link(pp,label,url);source.append(url)
d.save(OUT/'DATA_698_Midterm_Paper_2026-10-28.docx')
(QA/'paper_text.md').write_text('\n\n'.join(source),encoding='utf-8')

# A separate concise preparation sheet keeps the paper within its assignment scope.
d=newdoc();source=[]
d.styles['Normal'].font.size=Pt(11)
d.styles['Normal'].paragraph_format.line_spacing=1
d.styles['Normal'].paragraph_format.space_after=Pt(4)
for name in ['Heading 1','Heading 2']:
    d.styles[name].paragraph_format.space_before=Pt(6)
    d.styles[name].paragraph_format.space_after=Pt(4)
p('DATA 698 Code Walkthrough and Submission Notes','Title')
p('David | October 28, 2026','Subtitle')
h('A ten minute walkthrough')
for title,body in [
('1 Frame the comparison','Explain CDPs as public pickup locations. A minimizes population-weighted distance; B changes only weights to P(1 + αS). Both use the same 2,226 tracts, 431 candidate properties, and frozen directed distance matrix.'),
('2 Show input integrity','Open input_validation.json and the matrix checksum record. Explain 827,895 finite pairs, 131,511 forbidden disconnected pairs, and why mainland and Staten Island coverage is feasibility rather than a borough quota.'),
('3 Explain the algorithm','Show src/models/pmedian.py: nearest_two, best_swap, descent, greedy_add, reconstruct, and metrics. Closing one selected park and opening another is one swap. Twelve starts reduce dependence on initialization; they do not prove global optimality.'),
('4 Show experiment control','Show src/models/run_experiments.py and scenario_selection_before_model_B.json. Five A baselines come first, then B at 5/20/80 and coefficient checks at 20. Explain why the pilot and α = 0 reuse do not increase the ten-specification count.'),
('5 Reconstruct one result','Open runs/p020_alpha0 and runs/p020_alpha1: selected_facilities.csv, tract_assignments.csv, result.json, restart_log.csv, and validation.json. Identify B079 → B054 and verify that 19 sites are shared. Recompute ordinary means using P, not B’s modified weights.'),
('6 Present the checks and findings','Show tables/independent_solution_validation.csv and report_results.py. Explain the independent complete one-swap checks. At 20 sites: overall +0.31 m, high SVI −19.62 m, 31 high-SVI tracts worse. Show the map, then preserve the unfavorable p = 5 result.'),
('7 Disclose computational limits','Open evidence/full_milp_pilot_benchmark.json. The separate 60-second MILP benchmark returned no incumbent or usable bound. A time limit is not infeasibility, and a checked local optimum is not a certified global optimum.')]:
    h2(title);p(body)
h('Questions to be ready to answer')
p('Why use state-relative SVI? It is the verified source rank; ≥0.75 is not NYC’s top quartile. Why can B worsen the subgroup at p = 5? Its continuous objective differs from the threshold subgroup metric. Why are the selected parks hypothetical? Area and proxy access do not verify operational suitability. Why avoid walking minutes? The matrix measures directed network meters from approved nodes, not observed journeys.')
page();h('Unresolved issues and author checks')
p('No discrepancy was found in the audited headline means, saved assignments, site swap, or high-SVI loss count. All ten saved solutions were reconstructed against the archived matrix for nearest distances, population totals, weighted objectives, overall means, and high-SVI means. No new optimization was run.')
for title,body in [
('Submission details','The paper uses “David,” matching the revised proposal. Add your full name or instructor details if required. Read the draft in your own voice and follow course expectations for acknowledging assistance. The syllabus requests a separate instructor walkthrough; scheduling or sending the paper has not been performed.'),
('Final project limitations','Global optimality and uniqueness remain unresolved. Revisit four origin/access holds (11,576 residents), Sea Gate (5,269), eleven missing-rank tracts (10,895), the unmatched row of unknown population, and 198 eligible no-proxy properties. These are documented research limitations, not blockers to an honestly bounded midterm.'),
('Deferred robustness','The 2020–2024 ACS population comparison, broader access-policy and acreage sensitivities, and operational suitability assessment were not completed for this paper. Keep them in future work until executed and validated.'),
('Source verification','Live checks confirmed the main literature records, the CDC documentation, the 2015 NYCEM release, the dated 2026 job posting, and solver status definitions. NYC Open Data landing pages expose little text to the browser; data vintage and analytical snapshots follow the archived project evidence. The literature supports the approach, not the chosen α values or distance thresholds.'),
('Reproduction evidence','The accepted matrix is present in outputs/approved_midterm_matrix_2026-10-25 and its archived ZIP. The paper audit read the ZIP directly and verified the matrix checksum before reconstructing outcomes from the ten saved site sets. Saved reports and assignments support a walkthrough without launching optimization again. Use the recorded package versions for a later full reproduction.'),
('Status reconciliation','The modeling memo’s opening “pending approval / no runs” status is stale. Later execution authorization, ten completed run folders, and validation reports supersede it. Do not present the memo’s original ten-minute MILP proposal as the executed benchmark budget.')]:
    h2(title);p(body)
h('Useful project locations')
p('Project root: C:\\Users\\rahar\\Desktop\\Fall 2026\\nyc-cdp-equity-efficiency\nEvidence and outputs: outputs/modeling_2026-10-28/\nExecution decisions: docs/modeling/execution_decisions_2026-10-28.md\nReproduction entry point: src/models/run_modeling.py\nEnvironment record: outputs/modeling_2026-10-28/environment.json')
d.save(OUT/'DATA_698_Walkthrough_and_Open_Issues_2026-10-28.docx')
(OUT/'DATA_698_Walkthrough_and_Open_Issues_2026-10-28.md').write_text('\n\n'.join(source),encoding='utf-8')
print(json.dumps({'status':'created','audited_saved_runs':len(audit),'paper_word_count_approx':len((QA/'paper_text.md').read_text(encoding='utf-8').split()),'outputs':[x.name for x in OUT.iterdir()]},indent=2))
