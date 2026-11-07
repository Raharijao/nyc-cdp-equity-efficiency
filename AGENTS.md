# Project instructions

This repository contains a DATA 698 capstone comparing equity and efficiency in NYC CDP candidate placement.

- Preserve files under data/raw/ as exact intake copies. Do not modify, rename, transform, unzip, clean, convert, or overwrite raw datasets without explicit user approval.
- Write derived data to data/interim/ or data/processed/ and record provenance.
- Use Python; notebooks are for exploration and src/ is for reusable code.
- Use project-relative paths. Treat tract FIPS/GEOID values as strings to preserve leading zeros.
- Do not substitute datasets or geographies without explicit approval.
- The optimization unit is the 2020 Census tract. Use E_TOTPOP as the primary SVI population field and RPL_THEMES as the primary vulnerability field, subject to documenting valid values and missing-data treatment before modeling.
- Researcher-constructed CDP candidates are not official NYCEM sites.
- data/raw/parks_access/ currently holds Walk-to-a-Park service-area polygons, not park entrance points. Do not use these polygons as point access locations.
- Keep the archived OSM graph fixed for comparisons; retain disconnected components and document the pedestrian-cycleway supplement. Do not silently redownload or repair raw network files.
- Do not commit raw datasets, large OSM/network files, generated matrices, or generated results without explicit approval. Review docs/git_tracking_proposal.csv first.
- Record methodological decisions in docs/decision_log.md and new datasets in docs/data_manifest.csv. Do not invent provenance, dataset years, official status, or research decisions.

## Feedback applied on 2026-10-18

- Missing entrances block routing and candidate access-point creation, not SVI/tract/Parks cleaning or graph QA.
- Preserve populated tracts with unavailable ranks; flag rank_unavailable, do not impute, and defer the common modeling cohort.
- One GISPROPNUM is one preliminary property for this snapshot. No extra grouping approval is needed for an identity crosswalk.
- Geometry repairs may be proposed in interim outputs; do not accept them as candidate geometry or choose eligibility rules without the research decision.
- Component counts alone are not a methodological failure. Assess actual origin/access component assignments when those points are available.
- ACS sensitivity and Community District reporting are deferred. Use docs/implementation_priorities.md and cleaning_decisions.json for stage-specific dependencies.
- A new coherent OSM acquisition is authorized as a separate interim version. Preserve the original mixed-date raw archive and report the new source timestamp honestly; do not silently promote failed or stale acquisitions.

- Current successful artifacts are listed in docs/current_artifacts.json. Use the separately frozen coherent network there for future work; preserve data/raw/osm as historical intake. SVI ranks have been verified as New York state ranks against a byte-identical official CDC extract.

## Approach A authorization — 2026-10-19

The project lead approved testing shortest walking-network distance to Parks property boundaries via validated OSM pedestrian crossing proxies, including conservative single-access sensitivity, and EPSG:32618 meters for working QA. This supersedes the earlier entrance-data block only for provisional proxy testing. It does not approve candidate eligibility, all intersections, origin/cohort/disconnect rules, repairs, a final matrix or optimization. Proxy passes remain computational screens, not official or field-verified entrances. Graph-wide foot/access restriction and pedestrian override handling must be settled for an approved routing view; preserve the frozen archive.


## Midterm implementation authorization — 2026-10-25

User approved the midterm configuration in docs/midterm_spatial_configuration_2026-10-25.json, superseding the earlier unapproved candidate/cohort/repair/primary-policy gates. Primary routing retains specified flagged access; conservative routing is sensitivity only. Fourteen named repairs are accepted in new analysis geometry; preserve originals. Common cohort excludes missing ranks in both models, preserves unmatched tract and Sea Gate with explicit reasons. Candidate-independent origins must remain inside the largest tract polygon and within 250 m. Unquantified trivial/isolated-component handling and additional failures remain explicit QA gates. Current integration outputs are provisional: 12 additional tracts / 49,540 people block matrix construction. Never silently discard them, select origin nodes by candidate reachability, or run optimization. Reuse outputs/midterm_integration_2026-10-25 and its scripts; preserve raw/frozen inputs.


## Final pre-matrix review evidence — 2026-10-25

The accepted October 25 baseline is immutable for this review. Active tract/Parks CSV source CRS is now verified as EPSG:4326 geographic export using official metadata and 20 exact sampled geometries; preserve existing EPSG:32618 transformations. See outputs/final_prematrix_review_2026-10-25. All 12 tracts /49,540 residents remain unresolved until approval. The proposed compact-component rule and eight individual node options are proposals only; do not adopt them or exclude the residual cases without approval. No matrix or optimization has been authorized past the outstanding gates.

## Approved corrections and preliminary matrix — 2026-10-25

The project lead subsequently approved the exact eight reviewed origin alternatives and temporary exclusion of the remaining four tracts / 11,576 residents. Preserve all 2,325 master rows, original and baseline origins, and exact exclusion reasons; revisit all four for the final analysis and do not call them physically unreachable. This scoped approval supersedes the preceding pending gate for these cases only. Outputs in outputs/approved_midterm_matrix_2026-10-25/ contain the 2,226-tract / 8,594,727-resident, 431-property common A/B universe. Use its checksummed matrix only after its final QA passes. Preserve +infinity for disconnected pairs; never turn them into zero or arbitrary penalty distances. Source graph, approved primary graph, accepted baseline and prior review evidence remain unchanged. Do not run optimization or commit/push without further authorization.

## Modeling execution authorized and completed — 2026-10-28

The project lead explicitly authorized the p-median phase, superseding the prior optimization prohibition and revised memo's pending approvals for the specified midterm experiments. Preserve `docs/references/06_modeling_execution_authorization_2026-10-28.txt` and `docs/modeling/execution_decisions_2026-10-28.md`. Model A uses E_TOTPOP; Model B uses E_TOTPOP×(1+alpha×RPL_THEMES), with alpha 1 primary and 0.5/2 sensitivity. High SVI is NY-state RPL_THEMES≥0.75. Both use the same frozen cohort, candidate keys and matrix. No capacity, borough quota, artificial connection or arbitrary infinity replacement is allowed.

Completed results are `outputs/modeling_2026-10-28/`: five baseline counts, three A/B comparisons at p=5/20/80, and alpha checks at p=20. All ten scientific runs passed independent QA. They are multi-start one-swap local optima, not certified global optima; preserve that distinction. The full MILP benchmark timed out without an incumbent and must remain disclosed. Do not overwrite the accepted matrix or earlier evidence, expand the research design, or commit/push without further authorization.
