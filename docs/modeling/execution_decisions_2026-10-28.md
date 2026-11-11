# Modeling decisions — October 28, 2026

Both models select exactly *p* uncapacitated properties from the same 431 candidates and serve the same 2,226 tracts. Model A weights distance by tract population. Model B uses population × (1 + α × SVI), with α = 1 for the main comparisons and 0.5 and 2 for sensitivity. High-SVI tracts have a New York State rank of at least 0.75. A rank of zero is valid; missing ranks are not imputed.

**Reachability.** Disconnected assignments are forbidden. The network has two disjoint service regions, each requiring at least one selected facility for full coverage. All tested counts are feasible without borough quotas.

**Facility counts.** The p = 20 pilot also served as the 20-site run in the Model A grid of 5, 10, 20, 40 and 80. Before running Model B, we selected the two endpoints and the interior count where the normalized baseline mean-distance curve fell farthest below the line joining its endpoints on a log₂(p) scale. This yielded 5, 20 and 80 sites. The 20-site scenario was used for maps and α sensitivity. These are hypothetical counts, not estimates of operational capacity.

**Solution quality.** Each of the ten specifications used 12 seeded starts. The search evaluated every one-site replacement and retained the best feasible solution found. Assignments, objectives, accessibility metrics and the final one-swap neighborhoods were checked independently. The solutions are local optima; global optimality was not established.

The separate p = 20 SciPy–HiGHS benchmark had 828,326 variables, 830,122 constraints and 2,484,116 nonzero coefficients. With a 60-second solver limit and a 0.1% gap target, it returned no feasible incumbent or usable bound (67.3 seconds elapsed; 3.17 GB peak working set). That timeout does not imply infeasibility.

**Evaluation.** Accessibility measures use actual population in both models. Coverage is reported within 500, 1,000, 2,000 and 5,000 m. The weighted median and P90 are the first distances at which cumulative population reaches 50% and 90%. Ascending GISPROPNUM breaks exact assignment ties; changes within 1e-6 m count as unchanged.
