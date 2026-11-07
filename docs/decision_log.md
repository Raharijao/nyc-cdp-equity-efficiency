# Decision log

## 2026-10-18 â€” Repository intake

- Created the requested structure and copied all supplied source files without renaming or transformation. Original download folders remain intact. Every copy is checked with SHA-256; docs/data_manifest.csv records one row per source file.
- Kept the complete frozen OSM bundle together under data/raw/osm/ as an immutable intake archive. Its GraphML/GeoPackage are already derived acquisition artifacts, not raw OSM entities; exact Overpass responses remain in source_cache/. No network regeneration was performed during repository setup.
- Established the 2020 Census tract, E_TOTPOP, and RPL_THEMES conventions from the supplied project instructions. Weight normalization, exclusions, missing-value handling, candidate eligibility, p values, and solver selection remain undecided.
- Population-weighted versus vulnerability-weighted p-median placement is the planned comparison. No accessibility calculations or optimization have been run in this repository.
- Adopted local-only raw data and generated outputs as the initial Git exclusion policy. No initial commit or remote publication before review of the tracking proposal.

## Data issues requiring resolution before analysis

- The supplied parks_access folder contains Walk-to-a-Park service-area MULTIPOLYGON CSV data and a Polygon shapefile (shape type 5). These are not park entrance points. Do not use them as point destinations or replace them silently.
- No separate ACS or community-district source files were found. Their directories are empty placeholders. Whether additional datasets are needed is a research decision.
- Census tracts and Parks Properties were supplied as CSV exports containing polygon geometry fields. They are preserved as received; no conversion was performed.
- Source URLs, vintages, licensing, geographic coverage, and suitability of non-OSM datasets require review against the supplied documentation. Dates in filenames are not assumed to be observation years.
- Researcher-constructed candidate sites must not be represented as official NYCEM sites.

## 2026-10-18 — Git/GitHub setup authorization

- User authorized the initial project-only commit and creation/push of a private GitHub repository named nyc-cdp-equity-efficiency.
- Reviewed the complete project, strengthened ignore rules, and verified all 40 intake hashes before staging. Raw data and generated artifacts remain excluded; no data/raw/ files were edited.
- Track project documentation, environment specifications, and folder placeholders. See git_tracking_review.md. main is the initial branch. Keep the remote private.

## 2026-10-18 — Feedback applied and core preparation executed

- Replaced global release gating with stage-specific readiness. Missing entrances do not block cleaning; ACS and Community Districts are deferred.
- Executed and verified SVI/tract/Parks core preparation, preserving the 11 missing-rank populated tracts and the unmatched tract with null population. No cohort/filter/imputation policy was invented.
- Confirmed the SVI file is byte-identical to the official CDC New York state 2022 extract; state ranking interpretation is verified.
- Applied the one-GISPROPNUM identity property mapping and emitted 14 unaccepted geometry repair proposals with per-feature diagnostics.
- Verified original graph topology and retained all components; actual origin/access component feasibility remains pending.
- Acquired and checked one coherent OSM response dated 2026-10-18T17:42:21Z. The new separately frozen interim graph is preferred for future work; the mixed-date raw archive is unchanged.
- Current paths and detailed evidence are in current_artifacts.json and feedback_implementation_report.md. All 40 raw hashes still match; derived files remain ignored by Git.

## 2026-10-19 — Remaining integration diagnostics and proposal check

- Reused completed cleaning and the coherent frozen graph. Read the supplied DATA698_Proposal.docx directly; preserved it and all 40 raw inputs.
- Produced observed inventories, draft category/subtype/jurisdiction lookups, 0.5/1/2 total-property-acre scenarios, property samples, maps, tract-origin experiments and 14 pending geometry-review panels.
- Draft proposed-pass counts are 811/623/344; these are not approved candidates. Triangle/Plaza remains combined and in review.
- Attribute-only proposed principal cohort is 2,231 tracts / 8,611,572 people. Missing-rank and unmatched records remain integrated; no final cohort is approved.
- Diagnostic nearest-node snaps place that cohort on 32 graph components; 30 of its tracts snap to components smaller than 1,000 nodes. Do not freeze the origin or p grid before access/component review.
- Classified an OSM access proxy as an unspecified measurement extension requiring explicit approval, not an already-authorized method. No matrix, optimization, proxy source acquisition or final policy approval occurred.
- See outputs/integration_diagnostics_2026-10-19/integration_review.md and current_artifacts.json. Validated editable lookup behavior, nested scenario sets, pending repairs, and unchanged raw hashes.


## 2026-10-19: Approach A authorized; provisional spatial QA

The project lead approved shortest walking-network distance in meters to Parks properties represented by validated OSM-derived pedestrian path-boundary crossing proxies, including a conservative single-access sensitivity test. These are research proxies, never official entrances. This authorizes implementation and testing, not blanket acceptance of intersections, candidate eligibility, disconnected-demand exclusions, final origins, geometry repairs, a final cost matrix or optimization.

The project lead separately approved EPSG:32618 (meters) for working spatial QA. Provenance of the CSV source CRS remains unresolved; existing longitude/latitude interpretation is retained and flagged. All property access tests use an explicitly unapproved eligibility superset. Invalid original property geometries are held out; existing repair proposals remain pending. Technical crossing tolerances, origin outlier thresholds and fixed single-access selection are diagnostic conventions, not silently approved research policies. No graph connections are added.


### Approach A QA findings (not policy approvals)

The provisional all-property superset produced 8,059 screened crossing records on 909 properties; 1,152 properties have no passed proxy, including 14 invalid-geometry holdouts. Both origin methods preserve all 2,325 tracts. Nineteen centroids are outside their tracts; largest-component origins have six preliminary snaps >250 m. Forty-four largest-component origins, including 32 populated tracts (135,912 known residents), have no passed access proxy in their frozen component even in this superset. Ten sample routes across all five boroughs passed independent distance arithmetic and single-access bounds; four no-path cases/controls were confirmed. No flagged restricted edges occur in the ten successful sample paths.

Material pending gate: the frozen graph contains 498 directed arcs exactly foot=private and 11,880 arcs flagged for foot/access restriction review (some may have pedestrian overrides). Approve restriction/override handling in a documented routing view without changing the archive before constructing the final cost matrix. Two sample origins lie within their target property; one snaps outside onto a disconnected component. Boundary-proxy costs do not authorize zero-cost access or an interior facility location. Source CSV CRS provenance, candidate filter, repairs, final origins/connectors, proxy acceptance/aggregation, common cohort and disconnected-demand rules remain pending. Report and maps: outputs/approach_a_spatial_qa_2026-10-19/. No final core, matrix or optimization produced.


## 2026-10-19: Focused 44-origin/restriction investigation (provisional)

The project lead authorized investigating existing exceptions, source access tags, a derived restricted routing view, missing proxies, and one self-contained evidence ZIP. The frozen source and all prepared/raw inputs are unchanged. All 44 original origin exceptions remain; no origin was moved, resident dropped, edge added, final matrix built or optimization run.

All 32 populated cases (135,912 residents) have plausible representation/snap problems. Thirty-one cases (130,643 residents) have a reachable-node probe within 250 m in the same largest polygon. Coney Island–Sea Gate tract 36047033600 (5,269 residents) has a longer 382.5 m alternative. These target-aware diagnostic probes do not define a permissible final origin-selection rule, and their actual connectors remain unvalidated. No positive-population physical unreachability is established.

Source-specific precedence adjudicates the original 11,880 review arcs as 11,618 exclusions, 260 pedestrian overrides and two ambiguous gate arcs. All 498 exact foot=private arcs are excluded in the provisional general-public view. Edge-local gate/barrier and conditional/destination holds yield 1,075,080 retained original directed arcs and 9,967 weak/strong components, with every source node retained. Fixed-origin/proxy failures increase to 104 tracts (81 populated; 314,333 residents), including 49 newly failing populated tracts (178,421 residents). This conservative scenario does not prove physical resident isolation and is not adopted as the final routing policy. Ten prior successful sample routes retain their costs. Three already-extracted crossings pass a corrected same-source pedestrian-override screen, restoring none of the original 44.

Technical tag-precedence corrections and the derived test view elaborate the proposal and Approach A. Final origin/connectors, inside-property rules, eligibility/acreage rules, repairs, proxy acceptance, time/conditional/gate policy, common cohort and disconnected-demand treatment still require project decisions. Source CSV CRS provenance remains unresolved. Packet: outputs/focused_reachability_review_2026-10-19.zip; report and local-asset HTML gallery in the sibling output directory.


## 2026-10-25 — Approved midterm spatial integration implemented; matrix gate held

Authority: project-lead APPROVED attachment plus Planning GPT configuration supplied by the user. This supersedes prior pending decisions for the primary >=1 total-property-acre screen (0.5/2 sensitivity), allowed/review/excluded categories, joint DPR flags, all 14 named repairs, the common SVI population cohort, and primary vs conservative routing policy. Frozen source and raw files remain unchanged. Configuration: docs/midterm_spatial_configuration_2026-10-25.json.

Proposal commitments: shortest pedestrian-network distance in meters, one GISPROPNUM per property, population vs vulnerability-sensitive comparison. Implementation refinements: source-way-specific permission precedence, retained/flagged conditional and gate access, same-edge crossing offsets, candidate-independent largest-part origins within 250 m, retained original geometry/origin records. Midterm limitations: computational proxies are not official entrances; CSV source CRS remains inferred; trivial/isolated origin component definition remains unquantified in the approval.

Results: 629 attribute-eligible properties, 198 without validated proxies, 431 routable candidates / 4,224 proxies. Primary 1,088,860 arcs / 5,780 weak components. All 14 repairs adopted in new analysis fields. 2,218 tracts / 8,556,763 people currently assigned and reachable; NOT an approved reduced cohort. Beyond Sea Gate, 12 principal-cohort tracts / 49,540 people remain blocked (3 origin manual review; 9 no reachable screened candidate). The 11 missing-rank tracts / 10,895 people are excluded from both models as approved; unmatched 36085990100 preserved without imputation; Sea Gate / 5,269 people explicitly held. All 2,325 integrated rows retained.

Decision gate: no matrix until the additional tract failures, numerical/structural origin acceptability and CSV CRS provenance/assumption are resolved. No candidate-aware origin rule adopted. Conservative graph retained for sensitivity; optimization remains deferred and was not run. Full evidence: outputs/midterm_integration_2026-10-25/implementation_report.md. No commit or push.


## 2026-10-25 — Final focused pre-matrix review of the accepted baseline

The user accepted the October 25 integration pass as the implementation baseline and authorized a focused read-only exception/CRS review. Baseline candidate counts remain 629 attribute-eligible, 431 routable and 198 no-proxy exclusions. All 12 additional unresolved tracts / 49,540 residents remain in the data; no new origin assignments or exclusions were applied.

Source-CRS interpretation is now VERIFIED for the active tract/Parks CSVs using official portal schema/datatype metadata and 20 exact geometry-coordinate sample matches (two per borough per source). EPSG:4326 longitude/latitude export -> EPSG:32618 working coordinates remains unchanged. The missing original acquisition receipt is not recovered; this is CRS verification with retrospective source identification, not full-file byte provenance. The unused service-area CSV remains strongly inferred and does not block current routing. Evidence: outputs/final_prematrix_review_2026-10-25/csv_crs_provenance.md.

A deterministic component QA rule is PROPOSED ONLY: <=2 nodes, or 3–20 nodes with <=400 m footprint diagonal, <=1500 m physical nonloop edge length, no through-street ways, and only local pedestrian/service way types. It flags origins for review, never deletes graph components. It affects 14 assigned origins / 41,347 people overall, including 7 principal-cohort origins / 33,812 people. Six focus cases / 27,921 people have independent hypothetical alternatives that reach candidates afterward. Two larger-component individual alternatives are also documented; all eight / 37,964 people require approval. Four cases / 11,576 people would remain after those hypothetical approvals, requiring explicit treatment. No proposed rule or node is adopted.

Classification: A 3 tracts /5685; B 5/24978; C 2/6876; D 1/5891; F 1/6110. No physical unreachability confirmed; policy effects do not imply access restrictions are incorrect. Matrix remains blocked pending explicit origin/treatment decisions and repeat QA. No optimization, commit or push. Full review: outputs/final_prematrix_review_2026-10-25/implementation_report.md.

## 2026-10-25 — Project-lead approval of eight corrections and four midterm holds

The project lead explicitly approved implementing the eight exact alternatives in the final pre-matrix exception package, preserving original snaps and baseline assignments. Six use the reviewed compact-component screen and two use individually reviewed candidate-independent alternatives. This approval applies to these eight cases / 37,964 residents, not a blanket replacement of every flagged local component. The corrections stay inside the largest tract polygon and the 250 m point-on-surface envelope; no private access, artificial edge or candidate-based node selection is authorized.

The four remaining cases / 11,576 residents are temporarily excluded from the preliminary walking-distance matrix and both midterm p-median models: Queens 36081066401 / 1,574 (449.2 m origin-envelope failure); Brooklyn 36047016400 / 997 (384.7 m origin-envelope failure, private restriction preserved); Staten Island 36085029102 / 3,114 (337.9 m origin-envelope failure); Queens 36081152901 / 5,891 (local designated-path component without a screened validated candidate crossing). All four remain in the integrated/master data with exact reasons, borough, population and RPL_THEMES, and must be revisited for the final analysis. These are methodological limitations, not physical inaccessibility findings. Existing Sea Gate and common missing-rank exclusions are unchanged.

Authority: the project lead's current chat instruction, “Project-lead decision approved for the October 28 midterm.” The authorized next step is exact-universe QA and, if it passes, construction of the preliminary meter matrix using the approved primary view and minimum cost across each property's validated crossings. Active CSV CRS provenance remains resolved. Optimization, raw/frozen source changes, and committing/pushing generated data are not authorized. Implementation and audit: outputs/approved_midterm_matrix_2026-10-25/.


### Approved midterm matrix validation result

Final QA passed: 2,226 modeled tracts / 8,594,727 residents, 431 candidate properties and 4,224 validated crossing proxies. The 959,406-cell directed meter matrix contains 827,895 finite and 131,511 explicit +infinity cells, all explained by disjoint components; every included tract reaches at least one candidate. No included origin is unresolved. Model A/B use identical row, candidate and distance keys. All protected inputs and accepted prior evidence remained unchanged. READY FOR PRELIMINARY P-MEDIAN MODELING, not final analysis; p-median was not run. Report: outputs/approved_midterm_matrix_2026-10-25/implementation_report.md. Matrix SHA-256: c49693f7130f5b5d036b0606a590aa1b1939a38bcda0f1b379bfc36496200729.


## 2026-10-28 — Authorized p-median experiments and validated heuristic results

The project lead authorized execution via docs/references/06_modeling_execution_authorization_2026-10-28.txt, including automatic progression, baseline-informed scenario selection and heuristic fallback. This supersedes the earlier no-optimization instruction and the memo pending approval checkpoints. Frozen spatial inputs and exclusions remain unchanged.

Implemented Model A population weights and Model B P*(1+alpha*S), primary alpha=1 and sensitivity 0.5/2; high-SVI group S>=0.75 (963 tracts /4,101,777 residents). Pilot p=20 passed. Completed A p=5,10,20,40,80, then selected main p=5,20,80 and map p=20 using the baseline-only transition rule before seeing B. Bands 500/1000/2000/5000 m are descriptive and fixed. See docs/modeling/execution_decisions_2026-10-28.md.

All ten scientific specifications completed with 12 reproducible starts each and independent scalar objective, nearest assignment, population metric and exhaustive one-swap-neighborhood checks. Every solution serves all 2,226 tracts from exactly p reachable selected candidates. No model is globally certified. The separate unpruned MILP pilot hit a 60-second solver limit without an incumbent or usable bound (67.3 seconds wall time, approximately 3.17 GB peak memory); preserve that failed technical attempt rather than calling it infeasible.

For p=5/20/80 respectively, B changes the population mean by +1.62/+0.31/+2.14 m and changes the high-SVI mean by +3.23/-19.62/-34.47 m. High-SVI access does not uniformly improve. At p=20, B replaces Saratoga Park B079 with Lincoln Terrace / Arthur S. Somers Park B054; positive alpha scenarios 0.5/1/2 return the same best set. All master records, protected inputs and the accepted matrix remain unchanged. Results: outputs/modeling_2026-10-28/. No commit or push.

## 2026-11-07 — Midterm reporting remediation without new optimization

The project lead requested narrowly scoped repository verification and presentation cleanup, explicitly prohibiting model reruns. Existing property-level records confirm 2,061 identity-mapped Parks properties, 945 passing combined attribute rules, 629 at least one acre, and 431 with validated access proxies. The 198 eligible no-proxy properties remain excluded. NTA reporting inherits source NTA2020/NTAName attributes by GEOID rather than a new spatial join; associated tract metadata identifies edition 26B, with historical export-receipt limitations retained. All 211 NTA means and the mainland/Staten Island finite-mask blocks were verified.

Current submission documents use B minus A consistently, cautious rounded interpretation of the p=20 mean differences, transparent researcher-selected thresholds, a simpler scenario description, and a research-focused walkthrough. The formal historical scenario-selection rule and its execution record are preserved unchanged; only its role in current scientific exposition was simplified. The introduction, literature review, research question, model design, cohort, candidates, matrix, selected sets, assignments, and scientific numerical findings remain unchanged. No optimization or MILP was run. Before/after checks verified 187 protected files. Revised 12-page paper, two-page walkthrough, original copies, sources, presentation tables, and audit evidence are in docs/midterm_remediation_2026-11-07/.


## 2026-11-07 — Repository consolidation and GitHub publication

The project lead requested directory consolidation and a GitHub push. Current navigation now leads to the revised submission and research walkthrough. Two redundant root files were removed after SHA-256 equality checks against retained canonical copies. Historical data, output packages, document backups, and scientific code remain intact. The tracking policy includes completed code and compact submission artifacts while excluding raw data, large networks, matrices, bulk outputs, and duplicate backup documents. No optimization was rerun. See docs/repository_consolidation_2026-11-07.json.
