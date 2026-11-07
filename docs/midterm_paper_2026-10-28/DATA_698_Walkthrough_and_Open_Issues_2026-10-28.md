DATA 698 Code Walkthrough and Submission Notes

David | October 28, 2026

A ten minute walkthrough

1 Frame the comparison

Explain CDPs as public pickup locations. A minimizes population-weighted distance; B changes only weights to P(1 + αS). Both use the same 2,226 tracts, 431 candidate properties, and frozen directed distance matrix.

2 Show input integrity

Open input_validation.json and the matrix checksum record. Explain 827,895 finite pairs, 131,511 forbidden disconnected pairs, and why mainland and Staten Island coverage is feasibility rather than a borough quota.

3 Explain the algorithm

Show src/models/pmedian.py: nearest_two, best_swap, descent, greedy_add, reconstruct, and metrics. Closing one selected park and opening another is one swap. Twelve starts reduce dependence on initialization; they do not prove global optimality.

4 Show experiment control

Show src/models/run_experiments.py and scenario_selection_before_model_B.json. Five A baselines come first, then B at 5/20/80 and coefficient checks at 20. Explain why the pilot and α = 0 reuse do not increase the ten-specification count.

5 Reconstruct one result

Open runs/p020_alpha0 and runs/p020_alpha1: selected_facilities.csv, tract_assignments.csv, result.json, restart_log.csv, and validation.json. Identify B079 → B054 and verify that 19 sites are shared. Recompute ordinary means using P, not B’s modified weights.

6 Present the checks and findings

Show tables/independent_solution_validation.csv and report_results.py. Explain the independent complete one-swap checks. At 20 sites: overall +0.31 m, high SVI −19.62 m, 31 high-SVI tracts worse. Show the map, then preserve the unfavorable p = 5 result.

7 Disclose computational limits

Open evidence/full_milp_pilot_benchmark.json. The separate 60-second MILP benchmark returned no incumbent or usable bound. A time limit is not infeasibility, and a checked local optimum is not a certified global optimum.

Questions to be ready to answer

Why use state-relative SVI? It is the verified source rank; ≥0.75 is not NYC’s top quartile. Why can B worsen the subgroup at p = 5? Its continuous objective differs from the threshold subgroup metric. Why are the selected parks hypothetical? Area and proxy access do not verify operational suitability. Why avoid walking minutes? The matrix measures directed network meters from approved nodes, not observed journeys.


--- PAGE BREAK ---


Unresolved issues and author checks

No discrepancy was found in the audited headline means, saved assignments, site swap, or high-SVI loss count. All ten saved solutions were reconstructed against the archived matrix for nearest distances, population totals, weighted objectives, overall means, and high-SVI means. No new optimization was run.

Submission details

The paper uses “David,” matching the revised proposal. Add your full name or instructor details if required. Read the draft in your own voice and follow course expectations for acknowledging assistance. The syllabus requests a separate instructor walkthrough; scheduling or sending the paper has not been performed.

Final project limitations

Global optimality and uniqueness remain unresolved. Revisit four origin/access holds (11,576 residents), Sea Gate (5,269), eleven missing-rank tracts (10,895), the unmatched row of unknown population, and 198 eligible no-proxy properties. These are documented research limitations, not blockers to an honestly bounded midterm.

Deferred robustness

The 2020–2024 ACS population comparison, broader access-policy and acreage sensitivities, and operational suitability assessment were not completed for this paper. Keep them in future work until executed and validated.

Source verification

Live checks confirmed the main literature records, the CDC documentation, the 2015 NYCEM release, the dated 2026 job posting, and solver status definitions. NYC Open Data landing pages expose little text to the browser; data vintage and analytical snapshots follow the archived project evidence. The literature supports the approach, not the chosen α values or distance thresholds.

Reproduction evidence

The accepted matrix is present in outputs/approved_midterm_matrix_2026-10-25 and its archived ZIP. The paper audit read the ZIP directly and verified the matrix checksum before reconstructing outcomes from the ten saved site sets. Saved reports and assignments support a walkthrough without launching optimization again. Use the recorded package versions for a later full reproduction.

Status reconciliation

The modeling memo’s opening “pending approval / no runs” status is stale. Later execution authorization, ten completed run folders, and validation reports supersede it. Do not present the memo’s original ten-minute MILP proposal as the executed benchmark budget.

Useful project locations

Project root: C:\Users\rahar\Desktop\Fall 2026\nyc-cdp-equity-efficiency
Evidence and outputs: outputs/modeling_2026-10-28/
Execution decisions: docs/modeling/execution_decisions_2026-10-28.md
Reproduction entry point: src/models/run_modeling.py
Environment record: outputs/modeling_2026-10-28/environment.json