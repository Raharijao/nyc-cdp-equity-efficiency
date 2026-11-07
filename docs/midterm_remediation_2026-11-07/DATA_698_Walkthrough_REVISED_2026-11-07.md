DATA 698 Research and Code Walkthrough

David | Revised November 7, 2026

A ten minute research walkthrough

1 Research objective  one minute

Compare population-only and vulnerability-sensitive potential CDP placement. Hold the same 2,226 tracts, 431 candidates, pedestrian network, and p within each comparison. Explain the question before showing code.

2 Data construction  one and a half minutes

Show the SVI population/rank inputs, tract geography, and Parks property screen. Use the verified screening table: 2,061 properties → 945 allowed attributes → 629 at least one acre → 431 with validated access proxies. Fourteen geometry repairs preserve property identity. One acre is a researcher-selected size screen, not operational certification. Show src/analysis/midterm_integration.py for the implemented rules.

3 Pedestrian accessibility  one and a half minutes

Explain tract representative points, retained network nodes, and property-crossing proxies. The researcher-selected 250 m tolerance limits origin displacement. Show the matrix concept: rows are tracts, columns are properties, and entries are directed network meters. Mainland and Staten Island are separate; service requires at least one selected site in each. Proxies are not verified entrances.

4 Optimization  one and a half minutes

Show the p-median objective and src/models/pmedian.py. A uses P; B uses P(1 + αS). Multiple starts and feasible one-site replacements seek lower weighted distance, stopping when no improving single replacement remains. All saved results passed independent checks. They are one-swap local optima, not certified global optima.

5 One worked comparison  one and a half minutes

Show the existing p = 20 site maps and selected_facilities.csv files. Nineteen of twenty sites are shared. The Brooklyn replacement is Saratoga Park B079 → Lincoln Terrace / Arthur S. Somers Park B054. Explain how nearest selected assignments produce distances, and why both models are evaluated using actual population.

6 Main findings  one and a half minutes

Use B − A throughout: negative means shorter distance; positive means longer. At p = 20, the aggregate mean is essentially unchanged (+0.3 m), while high-SVI mean distance is about 20 m shorter (−19.6 m). Show local gains and losses; 31 high-SVI tracts worsen. At p = 5 high-SVI mean distance increases about 3.2 m. At p = 20, α = 0.5, 1, and 2 give the same reported selected set.

7 Limitations  one minute

Acknowledge heuristic uncertainty, hypothetical facilities, proxy access, property restrictions, excluded tracts, and deferred population and acreage robustness. High SVI means ≥0.75 on New York State-relative ranks, not NYC’s top quartile or a ratio of commodity need. The p grid and coefficients describe study assumptions, not official service requirements.

Questions and remaining work

How were NTAs assigned

NTA2020 and NTAName are supplied with the DCP 2020 Census Tracts export and retained by GEOID. The associated metadata identifies edition 26B. No new centroid or overlap join was used. All 2,226 modeled tract memberships were checked; all 211 NTA means were recomputed with E_TOTPOP weights on B − A changes. The old CSV download receipt remains unavailable.

Why does B worsen the high SVI mean at five sites

Continuous vulnerability weights apply across all tracts. The cutoff-defined subgroup mean is a separate evaluation measure, so improving the weighted objective does not guarantee improvement for that subgroup.

What does the tiny aggregate change mean

It describes the saved solutions: aggregate mean access is essentially unchanged. It is not a precisely established operational price for equity or evidence of a small certified global gap.

If asked about numerical validation

The saved records document facility count, finite nearest assignments, objectives, metrics, and complete one-swap checks. Advanced initialization, seeds, matrix integrity records, synthetic tests, and the unsuccessful exact pilot remain available for follow-up rather than taking demonstration time.

Before submission

The document uses David from the proposal; add a full name or instructor information if needed. Review the draft in your own voice. No numerical discrepancy or methodological error requiring optimization was found in this scoped audit.

Work for the final project

Revisit four origin/access holds (11,576 residents), Sea Gate (5,269), eleven missing-rank tracts (10,895), the unmatched row with unknown population, and 198 eligible no-proxy properties. The 2020–2024 ACS population comparison, broader acreage and access-policy tests, operational suitability, and stronger global solution assessment remain deferred.

Keep the October 28 scientific outputs and historical decisions intact. The revised paper uses sparse, intermediate, and dense scenarios for explanation; it does not rewrite how those cases were historically selected.