from pathlib import Path
import argparse,csv,json,hashlib,math,html
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.styles import ParagraphStyle

ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--proposal',type=Path,required=True);args=ap.parse_args();out=args.out.resolve()
def read(name):
    with (out/name).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def write(rows,name):
    with (out/name).open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary=json.loads((out/'diagnostic_summary.json').read_text())
components=read('tables/origin_component_assignments_DIAGNOSTIC.csv')
active=[r for r in components if int(r['proposed_common_cohort_tracts'])>0]
small=[r for r in active if int(r['component_nodes'])<1000]
small_tracts=sum(int(r['proposed_common_cohort_tracts']) for r in small)
repairs=read('tables/park_geometry_review_DECISIONS_PENDING.csv')
for r in repairs:r['review_decision']='PENDING';r['review_note']='No human decision recorded; choose ACCEPT, REJECT, or DEFER';r['reviewer']='';r['review_date']=''
write(repairs,'tables/park_geometry_review_DECISIONS_PENDING.csv')
proposal=args.proposal.resolve()
with proposal.open('rb') as f:proposal_sha=hashlib.file_digest(f,'sha256').hexdigest()
register=[
('Property identity','Keep one GISPROPNUM per preliminary property.','2,061 unique IDs; already established project rule.','Distinct properties may still overlap; do not merge names/suffixes.','No new approval','Implementation refinement','Proposal 2 Candidate sites; 3 preprocessing: group/dissolve only as needed.'),
('Category / subtype','Use observed-value draft lookup; combined Triangle/Plaza stays REVIEW.','20 types; 356 combined labels; 39 subtype conflicts.','No category establishes CDP readiness; exclusions are assumptions.','Yes, final lookup','Elaboration with new research assumptions','Proposal 3 preprocessing permits explicit size/type/access screening; exact rules are deferred.'),
('Total acreage','Compare >=0.5, >=1, >=2 total property acres; do not choose yet.','Proposed-pass counts 811 / 623 / 344 under draft rules.','ACRES is not usable distribution area or facility capacity.','Yes, threshold','Elaboration / clarification','Proposal 3: exact park thresholds not fixed until inspection and validation.'),
('Jurisdiction','Retain DPR joint codes provisionally; private/ambiguous partners REVIEW.','33 coded values; DPR/Private and DPR/Lincoln Center occur.','Administrative code is not permission or verified access.','Yes, rule','New assumption within promised screen','Proposal 2 Candidate sites supports Parks universe but supplies no jurisdiction rule.'),
('Principal cohort','Recommend the same 2,231 positive-population, valid-rank tracts in both models.','8,611,572 people; 11 missing-rank tracts retain 10,895 people.','Exclusion omits 0.1264% of known SVI population; spatial rules still pending.','Yes, cohort','Elaboration requiring explicit choice','Proposal 2 Population and vulnerability; 3 Model B: common population and same tracts; documented missingness.'),
('Unmatched tract','Preserve 36085990100; matrix diagnostics allowed, model status pending.','Geometry exists; SVI population and rank are missing.','Resident population cannot be inferred as zero.','Later eligibility','QA elaboration','Proposal 3 preprocessing requires documented unavailable SVI; do not replace primary vintage silently.'),
('Tract origin','Test largest-component point-on-surface; do not freeze automatically.','6 low-area-share tracts; 134 snaps >100 m; 6 >250 m.','Geographic representative, not population center; CSV CRS provisional.','Yes, method','Implementation elaboration','Proposal 3 specifies tract demand locations and snapping, not a particular origin algorithm.'),
('Snap / components','Review component membership as well as displacement; never force links.','32 components in proposed cohort; 30 tracts on small components.','Short Euclidean snaps do not prove access, barriers or reachability.','Yes, snap rules','Integration QA elaboration','Proposal 3 network costs require feasible mapped paths; no artificial/ferry-link rule is specified.'),
('Primary cost','Recommend shortest walking-network distance in meters.','Proposal expressly allows distance or modeled walking time.','Normal mapped conditions; not actual disaster time.','Confirm convention','Explicitly permitted choice','Proposal 3 preprocessing and limitations explicitly permit network distance or modeled walking time.'),
('Facility counts p','Choose 3-4 scenarios after accepted counts AND component-access feasibility.','Draft counts are not final; multi-component coverage matters.','A doubling grid alone is not proof of feasibility or NYCEM capacity.','Yes, scenarios','Elaboration with feasibility condition','Proposal 3: fixed p values chosen after candidate universe; uncapacitated equal-capability facilities.'),
('Equity wording','Use vulnerability-sensitive / SVI-prioritized; measure distributional outcomes.','Proposal changes weights while holding other inputs constant.','Weighted p-median does not optimize every fairness statistic.','No, wording','Proposal-consistent clarification','Proposal 1 hypotheses and 3 interpretation explicitly avoid assuming one model is preferable.'),
('Geometry repairs','Review all 14 maps and topology records individually; keep decisions pending.','14 valid proposals; each adds a hole; original overlay area undefined.','Small area change cannot certify topology or site meaning.','Yes, per repair','Data QA; boundary acceptance remains consequential','Proposal promises inspection/validation; repair process elaborates that promise without automatic acceptance.'),
('Candidate access','Prefer real entrances; any OSM/boundary proxy needs a separate approved method.','Supplied Walk-to-a-Park data are service polygons, not entrances.','Boundary intersection is not a verified gate or distribution location.','Yes, proxy change','Unspecified measurement extension; explicit amendment','Proposal 2-3 says official access points where available; it does NOT specify or approve an OSM proxy algorithm.')]
records=[{'decision':r[0],'recommendation':r[1],'evidence':r[2],'limitation':r[3],'needs_project_approval':r[4],'proposal_relationship':r[5],'proposal_evidence':r[6]} for r in register]
register[2]=tuple(list(register[2])[:2]+['Proposed-pass counts '+' / '.join(str(r['PROPOSED_PASS']) for r in summary['candidate_scenarios'])+' under draft rules.']+list(register[2])[3:])
records=[{'decision':r[0],'recommendation':r[1],'evidence':r[2],'limitation':r[3],'needs_project_approval':r[4],'proposal_relationship':r[5],'proposal_evidence':r[6]} for r in register]
write(records,'decision_register_and_proposal_consistency.csv')
style=ParagraphStyle('cell',fontName='Helvetica',fontSize=8.1,leading=10.2,spaceAfter=0)
title=ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=17,leading=20,textColor=colors.black)
smallstyle=ParagraphStyle('small',fontName='Helvetica',fontSize=8.3,leading=10.4,textColor=colors.HexColor('#384454'))
doc=SimpleDocTemplate(str(out/'one_page_decision_register.pdf'),pagesize=landscape(A4),leftMargin=26,rightMargin=26,topMargin=22,bottomMargin=20)
story=[Paragraph('NYC CDP integration decisions for the October 28 midterm',title),Spacer(1,5),Paragraph('19 October 2026 | Evidence from prepared local data and the supplied proposal. Recommendations remain proposed; no optimization or final eligibility approval.',smallstyle),Spacer(1,9)]
heads=['Decision','Recommendation','Observed evidence','Limitation','Project approval?']
data=[[Paragraph(h,ParagraphStyle('head',parent=style,fontName='Helvetica-Bold',textColor=colors.white)) for h in heads]]
for r in register:data.append([Paragraph(html.escape(v),style) for v in r[:5]])
table=Table(data,colWidths=[88,239,183,192,87],repeatRows=1,hAlign='LEFT')
table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#273746')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f3f5')]),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#bcc6cd'))]))
story+=[table,Spacer(1,7),Paragraph('Source notes: supplied DATA698_Proposal.docx, sections 2-3; local diagnostic tables; NYCEM 2015 exercise record. Detailed proposal crosswalk, assumptions, diagnostics, and sources are in the accompanying report and CSV. No source geometry or raw file was altered.',smallstyle)]
doc.build(story)
scenario_rows='\n'.join(f"| {r['threshold_acres']:g} | {r['area_only_pass']:,} | {r['PROPOSED_PASS']:,} | {r['REVIEW']:,} | {r['EXCLUDE']:,} |" for r in summary['candidate_scenarios'])
borough=read('tables/scenario_1_by_borough.csv')
borough_rows='\n'.join(f"| {r['borough']} | {r['PROPOSED_PASS']} | {r['REVIEW']} | {r['EXCLUDE']} | {float(r['proposed_pass_retention'])*100:.1f}% |" for r in borough)
report=f'''# Completing the remaining integration plan

The supplied response is a useful conceptual plan, but it does not close the architecture. This package supplies its missing observed counts, complete draft lookups, scenario maps, property samples, origin experiments, and individual geometry review maps. It also checks each recommendation against the actual supplied proposal. All completed cleaning and the frozen network are reused unchanged.

## Important corrections to the response

1. **Do not freeze the origin rule before component review.** All 2,325 proposed points are inside the largest polygon component, but nearest-node snapping places the proposed common cohort on **{len(active)} weak network components**. **{small_tracts} proposed-cohort tracts** snap to components with fewer than 1,000 nodes. These are diagnostic warning cases, not proof those tracts lack access. Nearest-node proximity alone can select an isolated path or fragment. A more distant, accessible street node may be preferable only after mapped/manual review; never connect fragments automatically.
2. **Triangle and plaza are not separate observed categories.** The source has 356 `Triangle/Plaza` properties, and `Sitting Area/Triangle/Mall` is also ambiguous. A name-based split would invent evidence. Keep the combined category in REVIEW until specific evidence disambiguates a property.
3. **Joint jurisdiction is not a single condition.** Parse both slash- and comma-separated codes. The draft retains other DPR joint-coded properties with a flag but sends `DPR/Private`, `DPR/Lincoln Center`, non-DPR codes and missing jurisdiction to review. Codes alone do not establish actual ownership, permission, usable space, or emergency readiness.
4. **Repair area change cannot serve as an acceptance rule.** All 14 originals are invalid. Their polygon symmetric-difference area is undefined; it must be NA, not zero. All 14 proposed repairs introduce an interior ring, even though area changes are numerically tiny. The packet therefore shows part/ring changes, defect-centered overlays, displacement/bounds diagnostics and a human decision template. No automatic <=1% acceptance is used.
5. **Candidate screening need not precede every computational matrix.** With stable property IDs and approved access representations, distances can be calculated for a useful candidate superset and subset later. Final screening is required for an approved analytical matrix, not inherently for computing reusable distances. Real entrance/access representations, valid origin/node assignments, coherent units and unreachable-path treatment remain genuine computational dependencies.
6. **A doubling p grid is insufficient.** First inspect which demand components each candidate can serve through its approved entrances. If each facility serves exactly one component, p must be at least the number of demand-bearing components; with multi-component entrance sets, check the component-to-facility incidence instead of asserting that bound universally. Every required component needs candidate access, and the selected p must permit complete service under the chosen model. A grid such as 5/10/20/40 is not approved by candidate counts alone.
7. **The OSM access proxy is not already authorized by the proposal.** Official access points “where available” leaves an implementation gap; it does not approve an OSM-boundary-intersection method. Such a proxy changes the access measurement and needs a specified method, labeling, checks and explicit approval. A crossing of a polygon boundary may be fenced, grade-separated or unrelated to a legitimate gate.

## Observed candidate evidence

The prepared dataset contains 2,061 unique properties, 20 TYPECATEGORY values, 33 populated SUBCATEGORY values (174 missing), and 33 populated JURISDICTION values (one missing). Reported acreage has no null or nonpositive values. CLASS is uninformative here because every value is PARK. Identity remains one GISPROPNUM per preliminary property.

### Draft total property-acreage scenarios

| Minimum total property acres | Acreage alone passes | Proposed pass under draft lookup | Review | Exclude for this scenario |
|---|---:|---:|---:|---:|
{scenario_rows}

Each row reconciles to all 2,061 properties. “Proposed pass” means the **draft** type/subtype/jurisdiction screen passes, total acreage meets the threshold, and original geometry is valid. It is not a final eligible CDP, a usable-area estimate, or a capacity estimate. Review includes unresolved geometry or categorical/administrative uncertainty. All reasons are retained even where another rule already excludes a property. Sets are nested as acreage thresholds increase.

The 1-acre draft illustrates geographic differences, not an approved choice:

| Borough | Proposed pass | Review | Exclude | Proposed-pass share of all borough properties |
|---|---:|---:|---:|---:|
{borough_rows}

See [common-scale scenario maps](maps/candidate_scenarios.png), [threshold losses](maps/threshold_difference.png), and [full map gallery](map_gallery.html). These maps show property distribution, not walking service coverage. Display points are not entrances.

### Proposed lookup and how to test it

The complete editable lookup is under `configuration/`; it enumerates every observed type and subtype. The JSON is expressly `approved: false` and leaves final eligibility null.

- Proposed ALLOW types: Neighborhood Park, Community Park, Flagship Park, Playground, Jointly Operated Playground, and Recreational Field/Courts. This is a research screen, not operational certification.
- Proposed primary EXCLUDE types: Garden, Cemetery, and Strip. These are conservative research assumptions to review, not NYCEM rules. Check the large excluded properties before adopting them.
- Proposed REVIEW types: all other observed categories, including the combined Triangle/Plaza, Nature Area, Mall, Parkway, Waterfront Facility, Buildings/Institutions, Managed Sites, Historic House Park, Undeveloped, Lot, and Operations.
- Secondary lookup may conservatively downgrade a property, never upgrade a category exclusion. Missing SUBCATEGORY adds a review-sample flag but is not a universal eligibility gate. The files list 39 type/subtype conflicts.
- Jurisdiction screening uses its own explicit lookup. DPR joint codes are not universally excluded; private/ambiguous partners remain in review. Unknown categories fail to REVIEW.

Review [the 159-property purposive sample](tables/questionable_property_review_sample.csv): closest above/below each acreage cutoff by borough; largest draft exclusions; smallest draft passes; large mixed triangle/plaza properties; joint/ambiguous jurisdiction; missing fields; subtype conflicts; and historical-exercise name matches. Historical matching does not establish current CDP status. Sample selection is deterministic, not a claim of statistical representativeness.

For a revised draft, copy the configuration, change only documented lookup entries, rerun the diagnostic classifier, compare counts/maps and inspect the property-level changes. Require exactly one classification per GISPROPNUM per threshold, no unknown category silently allowed, and monotone threshold retention under unchanged rules. **Select no final threshold from counts alone.** Check borough retention, geographic distribution and face validity together. ACRES must always be described as a minimum total Parks property acreage screening threshold.

From the project root, after installing `requirements-diagnostics.txt`, the editable lookup directory can be passed explicitly:

```powershell
python src/analysis/integration_diagnostics.py --root . --out outputs/integration_diagnostics_2026-10-19 --config-dir docs/candidate_screen_proposal_2026-10-19
python src/analysis/render_origin_review.py --root . --out outputs/integration_diagnostics_2026-10-19
```

The classifier reads proposed type/subtype/jurisdiction lookup files, validates coverage of observed values, and preserves all three requested thresholds. The JSON describes the fixed diagnostic policy; it is not a general rule-execution language. Change a copy for sensitivity work and use a new output directory. Final approved rules would require a separately documented integration step; this command never approves eligibility.

## Demand and tract origins

Recommend a principal comparison using the same 2,231 positive-population tracts with valid RPL_THEMES in both models, subject to spatial feasibility and project approval. Their known SVI population is 8,611,572. The 11 populated missing-rank tracts remain in the integration and diagnostic matrix universe; excluding them from both principal models would omit 10,895 people, **0.12636% of the known NYC SVI population** (8,622,467). That denominator excludes the unknown population of the unmatched tract. Do not claim the omission is harmless because the citywide percentage is small. A full-population Model A could be supplementary, with the changed cohort explicitly labeled; it cannot serve as the direct controlled comparator.

The 82 zero-population records remain integrated and can remain in QA/matrix data, but need not impose positive-demand service requirements. `common_model_cohort` is not finalized. The recommendation table records attribute-only recommendations separately from final eligibility.

For 36085990100, the [one-row report](tables/unmatched_tract_36085990100.csv) retains tract identifiers, island name, geometry/origin diagnostics, null population and rank, and pending model status. Document any eventual resident-population determination from an authoritative tract-compatible source and its vintage; do not infer zero from geometry, or silently mix a different population vintage into only one model.

Largest-component point-on-surface is a defensible **provisional test**, not a population center. The selection is deterministic (maximum metric area; source component order breaks exact ties). All points lie within their selected components. Under the provisional EPSG:4326 interpretation of CSV geometry, projected to EPSG:32618 meters:

- Six tracts have largest-component area share below 75%.
- Median nearest-node displacement is {summary['origin_diagnostics']['snap_median_m']:.1f} m; p95 is {summary['origin_diagnostics']['snap_p95_m']:.1f} m; maximum is {summary['origin_diagnostics']['snap_max_m']:.1f} m.
- 134 exceed the suggested 100 m review flag; six exceed 250 m. These are proposed flags, never automatic drops or validated acceptance thresholds.
- The longest displacement belongs to the unmatched island tract, not necessarily to the principal model cohort. The other five long cases remain explicit in the output table.
- The six low-area-share tracts, the top 1% longest snaps, and six worst-case schematic panels are mapped. The node-inside-largest-component alternative was calculated only for flagged cases; it is not automatically superior, and may still choose an isolated graph component.

Confirm the CSV source CRS before final spatial acceptance. Then review snap displacement **and** component membership, barriers/access, tract boundary crossing, and high-population cases. Retain all exceptions rather than changing the origin rule citywide to hide them. Candidate entrance components are not yet known, so unreachable-demand shares are not yet established.

## Pre-model conventions

Use **shortest pedestrian-network distance in meters under normal mapped network conditions** as the proposed primary cost. This is expressly permitted by proposal section 3. The frozen graph's `length` field is meter-based and was structurally checked; do not replace it with geometric length in degrees or feet. A uniform conversion `time = distance / speed` merely rescales every cost, so it does not change a fixed-p p-median solution. It adds no realism by itself. Do not call this disaster travel time or response time.

After accepted candidate counts and access/component feasibility are known, select 3-4 sparse-to-less-sparse analytical p scenarios, using a doubling-style sequence only when appropriate. Keep p below the accepted candidate count and check that service constraints are feasible. No value represents NYCEM capacity, current site totals, or an operational requirement. Under the proposal, facilities have equal service capability: **acreage screens do not become capacity weights**.

Use “population-weighted baseline versus vulnerability-sensitive (SVI-prioritized) p-median.” Weighting by SVI changes priorities; it does not prove an equity-optimal outcome, guarantee improvement for every vulnerable tract, or minimize worst-case access. Assess population-weighted burden, higher-SVI accessibility, distributions of gains/losses and geographic concentration afterward. The form and coefficients of f(SVI) remain unchosen.

## Compact geometry review

Open the fourteen panels in the gallery and the [decision template](tables/park_geometry_review_DECISIONS_PENDING.csv). For each property: inspect the full original and proposed geometry, the defect-centered overlay, validity reason, part/ring/type changes, centroid and bounding-box displacement, and diagnostic area. Record ACCEPT / REJECT / DEFER with reviewer, date and one-line justification. The initial decision is PENDING, not automatic acceptance.

If the new hole represents the intended footprint and the local repair is supported by the source linework, acceptance may be defensible. If the spatial meaning is ambiguous, retain DEFER and keep that property out of the accepted-geometry set until resolved. No universal 1%/5% rule proves correctness. A repaired property that is excluded under the final screen does not block unrelated candidates. Keep source geometry and repair version/hash separately in every case.

## What blocks the cost matrix

**Computational prerequisites:** approved tract-origin representation and source CRS; real or explicitly approved proxy access points linked to stable property IDs; access-to-node snapping with barrier/component QA; a rule for absent/unreachable paths; and a property-level multiple-entrance representation. Minimum distance over entrances assumes reaching any legitimate entrance represents access to the modeled property, not an interior CDP station. Approve and disclose that approximation; disconnected entrances must not create artificial transfer links.

**Needed for an approved analytical matrix, but not necessarily a reusable diagnostic superset:** final candidate screening and acceptance of repairs for affected properties. Preserve stable IDs to subset columns without rerouting when inputs/access representations do not change.

**Not matrix blockers:** SVI-rank modeling-cohort choices, the unmatched tract's population status, final p values, vulnerability coefficients, ACS sensitivity, and Community District reporting. They matter at their dependent stages. No access proxy, cost matrix, or optimization was created in this task.

## Proposal consistency checked against the actual document

The supplied proposal was read from `C:/Users/rahar/Desktop/Fall 2026/DATA698_Proposal.docx`; SHA-256 `{proposal_sha}`. See [the complete per-decision crosswalk](decision_register_and_proposal_consistency.csv).

Section 2 supports the common SVI population base, tract geography, Parks-derived candidate universe, frozen OSM network and official access points where available. Section 3 explicitly permits network distance or modeled walking time, postpones exact screening thresholds and p values, specifies identical model inputs except weights, and assumes uncapacitated equal-capability facilities. It does **not** explicitly prescribe largest-component origins, category/acreage/jurisdiction rules, the precise missing-rank exclusion policy, snap thresholds, minimum-over-entrances aggregation, or an OSM access-proxy algorithm.

Those first choices can elaborate the stated design when explicitly selected and disclosed; they are not already approved merely because the proposal permits a screen. The OSM proxy is an unspecified measurement extension requiring a clear amendment and sensitivity/validation. Replacing population vintage in only one model, using different demand cohorts in the principal comparison, adding acreage-based capacities, treating research sites as official sites, or claiming disaster-response/equity-optimal performance would depart from the controlled design.

## Sources and reproducibility

- Prepared project sources and checksums are in `diagnostic_summary.json`; all original cleaning outputs and raw files were read-only.
- Supplied proposal, sections 1-3, cited above. The separately mentioned finalized October 19 plan was not supplied; this check uses the actual proposal and pasted specialist response.
- [NYCEM 2015 exercise release](https://www.nyc.gov/site/em/about/press-releases/20150428_pr-nycem-hosts-commodity-distribution-point-exercise.page) verifies historical Kaiser Park/Utopia Playground exercises; it does not establish current site eligibility.
- [NYC Parks Walk-to-a-Park methodology map](https://www.nycgovparks.org/pagefiles/130/Walk-To-A-Park-bklyn__5b75adf903710.pdf) describes exclusions for a recreation-access analysis, not CDP eligibility criteria. Its rules are context, not an emergency-siting standard.

All outputs are diagnostic/proposed. No research choice was silently approved, and no optimization, source replacement, optional dataset acquisition, or GitHub push was performed.
'''
(out/'integration_review.md').write_text(report,encoding='utf-8')
(out/'proposal_source_record.json').write_text(json.dumps({'path':str(proposal),'sha256':proposal_sha,'title':'Efficiency and Equity in Potential Commodity Distribution Point Placement in New York City','source_label':'Initial Project Proposal, Fall 2026','sections_reviewed':['1 Introduction','2 Data','3 Data Analysis Plan'],'original_modified':False},indent=2),encoding='utf-8')
print('Wrote report, decision register PDF and per-decision proposal consistency CSV')
