# DATA 698 midterm remediation implementation report

Completed November 7, 2026. Scope: verify existing evidence and revise reporting; no optimization, network construction, eligibility change, or assignment replacement was performed.

## A Completed changes

All paths below are relative to the project root. Delivery folder: `docs/midterm_remediation_2026-11-07/`.

| Change | File modified or created in delivery folder | Action taken | Status |
|---|---|---|---|
| 1 Scenario explanation | Revised paper; revised walkthrough | Removed the formal p=20 selection formula; describe 5/20/80 as sparse/intermediate/dense. Historical selection evidence remains intact. | Complete |
| 2 Sign convention | Revised paper; walkthrough; presentation CSVs | Use B − A for both overall and high-SVI distance changes, with negative meaning shorter. Historical A − B fields remain unmodified. | Complete |
| 3 Small differences | Revised paper Table 3 and prose; walkthrough | Describe p=20 aggregate mean as essentially unchanged; use +0.3/−19.6 m displays and one decimal in comparison tables. | Complete |
| 4 One-acre screen | Paper section 4 and Table 2; candidate CSV | Identify researcher-selected size screen; add supported screening counts and operational caveat. | Complete |
| 5 Origin tolerance | Paper section 4; walkthrough | Explain researcher-selected 250 m displacement tolerance, reviewed alternatives, and unchanged exclusions. | Complete |
| 6 High-SVI subgroup | Paper section 3; walkthrough | Clarify state-relative ≥0.75 evaluation subgroup, not NYC's top quartile or need ratio. | Complete |
| 7 Coefficients | Paper section 5; walkthrough | Retain P(1+αS), main α=1 and weaker/stronger 0.5/2 assumptions without empirical calibration claims. | Complete |
| 8 Facility counts | Paper sections 5 and 7 | Retain all five baseline counts and ten specifications; avoid operational count recommendations. | Complete |
| 9 Coverage bands | Paper Table 4 and sparse-case prose; coverage CSV | Main table retains 500/1,000/2,000 m; retain 5-km tail context at p=5. | Complete |
| 10 NTA method | Paper section 6; walkthrough; verification findings | Document source attributes, associated 26B metadata, GEOID retention, population-weighted aggregation, and provenance limit. | Complete |
| 11 Terminology | Revised paper and walkthrough | Replace unsupported approval language with study rules, retained nodes, and primary policy terminology. | Complete |
| 12 Heuristic explanation | Paper section 6; walkthrough | Explain multiple starts, improving feasible single replacements, local stopping, and lack of global certification. | Complete |
| 13 Independent checks | Paper section 6 | Summarize saved-result checks; retain synthetic and detailed implementation evidence in original repository. | Complete |
| 14 Exact pilot | Paper limitations; walkthrough follow-up notes | Shorten unsuccessful MILP disclosure; distinguish no bound/incumbent from infeasibility and heuristic quality. | Complete |
| 15 OSM description | Paper section 4; walkthrough | Simplify access-policy and proxy explanation; preserve directed meter costs and operational caveats. | Complete |
| 16 Mathematical model | Revised paper section 5 | Preserve original equations, continuous assignments, binary sites, finite pairs, and common population evaluation. | Verified unchanged |
| Walkthrough structure | `DATA_698_Walkthrough_REVISED_2026-11-07.docx` and `.md` | Seven research-focused segments totaling ten minutes; remove routine audit demonstrations. | Complete |
| Archival preservation and QA | `pre_remediation/`, `evidence/`, `source/` | Preserve originals; render and inspect every page; verify scientific-file hashes and display values. | Complete |

The introduction, literature review, and exact research question are preserved from the original document. The paper remains 12 pages including references, in the original 12-point body format. It contains six tables and the original three figures. The walkthrough is two pages. Embedded figure bytes are identical; no figure regeneration was necessary because the existing graphics already use the correct sign or show unchanged levels.

## B Repository verification findings

### Candidate screening

| Screening rule in implemented sequence | Rationale | Properties removed | Properties remaining |
|---|---|---:|---:|
| Source identity mapping | One GISPROPNUM per property; no merging/dissolving | 0 | 2,061 |
| Fourteen geometry repairs in analysis copies | Restore valid feature geometry; retain originals | 0 | 2,061 |
| Combined retirement/category/subcategory/jurisdiction rules | Retain ALLOW, with EXCLUDE and REVIEW withheld | 1,116 | 945 |
| Reported total acreage ≥1 | Researcher-selected removal of very small properties | 316 | 629 |
| At least one validated boundary-crossing proxy | Computationally usable property access | 198 | 431 |

The source has 2,061 records, 2,061 distinct GISPROPNUM values, and 2,061 geometry feature rows. These are not counts of individual polygon parts. The identity crosswalk has one source feature per property. All fourteen reviewed repairs occur before the combined attribute eligibility test; no property is removed by those repairs. The screening reconstruction exactly matched every saved property-level status and eligibility flag.

Actual decision precedence in `src/analysis/midterm_integration.py:91` is: retired → category/subcategory conflict → category/subcategory exclusion → unresolved category/subcategory or nonpassing jurisdiction → ALLOW. The retired branch has zero properties in this snapshot; category conflicts have 7, category/subcategory exclusions 430, unresolved combined cases 679, and ALLOW 945. Thus 686 REVIEW and 430 EXCLUDE properties are withheld. Among category-ready properties, seven have nonpassing jurisdiction; this is a conditional diagnostic, **not** a separately applied global screening stage. Acreage then reduces 945 to 629. Proxy availability reduces 629 to 431. All subtractions use compatible nested property sets verified against implementation and saved flags.

Evidence:

- `src/data/clean_core.py:111`–161: raw identity checks, 2,061 property records, no dissolve, identity crosswalk, and repair proposals.
- `src/analysis/midterm_integration.py:83`–134: analysis repair replacement, combined rule precedence, acreage, and validated proxy membership.
- `data/raw/parks/Parks_Properties_20261018.csv`.
- `data/interim/core_66d52f0a53d01ca6/parks_attributes_clean.csv`, `parks_identity_crosswalk.csv`, and `parks_geometry_repair_review.csv`.
- `docs/candidate_screen_proposal_2026-10-19/`: the three lookup CSVs actually read by the adopted integration implementation. Their historical proposed labels were not rewritten.
- `outputs/midterm_integration_2026-10-25/tables/all_property_screen_and_access.csv`, `accepted_geometry_repairs.csv`, and `candidate_access_exceptions.csv`.
- New `evidence/candidate_screening_verified.csv`, `candidate_rule_branches.csv`, and `verification_findings.json`.

### NTA source and assignment

The reporting geography is 2020-based NTA membership supplied as **NTA2020** and **NTAName** attributes in NYC DCP's **New York City Census Tracts (2020 US Census)** export archived October 18, 2026. It is not a separate NTA polygon dataset and is not the previously planned Community District reporting method. The adjacent metadata identifies **edition 26B**, publication **May 19, 2026**, and defines both NTA fields. The historical export receipt is unavailable, so the precise CSV release cannot be independently certified as byte-identical to that edition. The revised paper distinguishes the associated metadata edition from this provenance limitation.

`clean_core.py` retains the source tract attributes through a one-to-one GEOID join with SVI. `approved_midterm_matrix.py:144` carries the NTA name into the all-tract GPKG layer. `report_results.py:80` merges that name into changes by GEOID and `report_results.py:91`–94 groups by borough and NTAName, calculating `sum(E_TOTPOP * (distance_B - distance_A)) / sum(E_TOTPOP)`.

The audit checked all 2,325 source-to-cleaned-to-GPKG NTA names, every one of the 2,226 modeled tract memberships, and all 211 reported NTA mean changes and population totals. Maximum recomputation residual was 2.28×10⁻¹³ m, floating-point arithmetic only. Every modeled tract has a nonempty source NTA code/name. Each borough/name grouping corresponds to one NTA2020 code. No centroid, representative-point, polygon-overlap assignment, or boundary-mismatch allocation was performed; source membership supplies one NTA per tract. No new spatial join was necessary or introduced.

Evidence:

- `data/raw/census_tracts/2020_Census_Tracts_20261018.csv`.
- `data/raw/census_tracts/Documentation_NYC_2020_Census_Tracts.pdf`: citation edition/date and NTA field descriptions.
- `src/data/clean_core.py:83`–109; `src/analysis/approved_midterm_matrix.py:144` and :213–217; `src/models/report_results.py:68`–94.
- `data/interim/core_66d52f0a53d01ca6/tract_svi_join.csv`.
- `outputs/approved_midterm_matrix_2026-10-25/final_midterm_universe_PROVISIONAL.gpkg`, layer `all_tracts_with_cohort_flags`.
- `outputs/modeling_2026-10-28/tables/tract_changes_p020.csv` and `descriptive_NTA_change_summary.csv`.

### Mainland and Staten Island feasibility

The matrix's finite mask has exactly two distinct row patterns with disjoint candidate supports. All 2,105 mainland tract rows are finite to all 391 mainland columns. All 121 Staten Island rows are finite to all 40 Staten Island columns. Every cross-block cell is +infinity. This accounts exactly for 827,895 finite pairs and 131,511 disconnected pairs in the 2,226×431 matrix. Tract county codes and candidate borough prefixes confirm the block labels.

At least one selected site in each block is necessary, because no origin can use the other block. It is sufficient because all pairs within each block are finite, under the unchanged uncapacitated model. This is a network feasibility condition rather than a borough quota. The simplified paper statement is supported without optimization.

Evidence: `outputs/approved_midterm_matrix_2026-10-25/preliminary_walking_distance_m.npz`; `outputs/modeling_2026-10-28/input_validation.json`; and new `evidence/verification_findings.json`. Matrix SHA-256 remains `c49693f7130f5b5d036b0606a590aa1b1939a38bcda0f1b379bfc36496200729`.

### Discrepancies and missing evidence

No computational discrepancy requiring an analysis change was found. The reporting inconsistency was the methods' historical A − B high-SVI improvement definition versus the table/map B − A convention; current submission wording and presentation CSVs now use B − A throughout. Original scientific CSV fields remain untouched. NTA edition provenance is bounded as stated above. No new candidate assumptions or geographic assignment method were invented.

## C Regenerated deliverables

All files are under `C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency\docs\midterm_remediation_2026-11-07\`:

- Revised paper: `DATA_698_Midterm_Paper_REVISED_2026-11-07.docx` and `.pdf`.
- Revised walkthrough: `DATA_698_Walkthrough_REVISED_2026-11-07.docx`, `.pdf`, and `.md`.
- Changed presentation tables: `tables/table2_candidate_screen.csv`, `table3_paired_comparison_rounded.csv`, `table4_main_coverage.csv`, and `table6_alpha_sensitivity_rounded.csv`.
- Audit report: `IMPLEMENTATION_REPORT.md` (this file).
- Machine-readable findings and integrity evidence: `evidence/verification_findings.json`, `final_verification.json`, `integrity_before.json`, and `integrity_after.json`.
- Regeneration sources: `source/revise_documents.py`, `audit_repository.py`, `final_verification.py`, and `render_documents.py`.
- Pre-remediation paper and walkthrough files: `pre_remediation/`; the original October 28 folder is also untouched.

The unchanged figures and full-precision numerical outputs remain at `outputs/modeling_2026-10-28/`. Presentation-only tables do not replace that scientific evidence. Exact generation instructions are in `README.md`.

## D Model integrity confirmation

| Item | Outcome |
|---|---|
| Optimization rerun | No |
| Distance-matrix contents changed | No |
| Selected-facility sets changed | No |
| Tract assignments changed | No |
| Scientific numerical findings changed | No |
| Display precision/labels changed | Yes, presentation only |
| Historical scenario-selection evidence changed | No |
| Original documents changed | No |
| Introduction, literature, and research question changed | No |

Before/after SHA-256 checks match for **187 protected files**, covering the accepted matrix package, completed modeling package, model implementation, modeling decisions, screening lookups, relevant source inputs, and original deliverables. Ten saved solutions were independently reconstructed against the accepted matrix to verify selected counts, finite nearest assignments, population totals, weighted objectives, overall means, and high-SVI means. The original independent one-swap validation remains preserved; this remediation did not relaunch its optimization code. All 211 NTA aggregates were recomputed from saved tract changes.

No hypothesis, p grid, coefficient, cutoff, origin limit, acreage rule, cohort, candidate set, assignment, or network cost was changed. The unfavorable p=5 subgroup result and p=20 B079→B054 swap remain visible. Local high-SVI losses, exclusions, and operational limits remain disclosed.

## E Unresolved issues

**Before submission:** add the author's full name if required (the inherited draft uses David), review the final wording, and follow the course's submission instructions. No substantive error requiring a model rerun or an unresolved reporting correction was identified.

**Can wait until the final project:** recover the historical source-export receipt if possible; review missing-rank/no-proxy and origin/access exclusions; perform deferred ACS population and broader acreage/access-policy robustness; assess operational suitability; and strengthen global solution-quality evidence. These are existing limitations rather than new remediation blockers.
