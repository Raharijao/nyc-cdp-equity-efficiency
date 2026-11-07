# Midterm Modeling Decision Memo — October 28, 2026

**Status: Revised recommendation, pending project-lead approval. No optimization has been run and no modeling code or data changes have been made for this revision.**

## 1. Purpose and approved study inputs

The study asks how incorporating social vulnerability changes potential Commodity Distribution Point placement and the tradeoff between overall walking accessibility and access for socially vulnerable communities.

Use the proposal, the latest October 25 approval and validation entries in `docs/decision_log.md`, and the report and metadata in `outputs/approved_midterm_matrix_2026-10-25/`. The approved preliminary universe contains **2,226 tracts, 8,594,727 residents, and 431 candidate Parks properties**. The matrix has **827,895 finite tract–candidate pairs** and 131,511 disconnected pairs.

Both models must use exactly these same tracts, populations, candidate properties, and directed walking distances. Facilities are uncapacitated and treated as equally capable; no capacity limits or borough quotas are introduced. Candidates are research locations, not official NYCEM sites. Distances are approved network-node-to-property-crossing costs, not complete doorstep journeys. Do not add assumed walkable connectors.

The preliminary exclusions remain unchanged: 27,740 known residents are outside the modeled cohort, with one additional unmatched record whose population is unknown. Preserve the documented reasons and acknowledge the limits on generalization.

## 2. Model A: population-weighted p-median

**Choose p candidate parks so that the population-weighted walking distance from census tracts to their assigned selected park is as small as possible.** Here, p is simply the number of properties selected.

Every included tract must be assigned to a selected park it can reach. With no capacity limits, assign each tract to its nearest reachable selected park. A tract with more residents contributes more to the total distance burden, so population remains the basic measure of demand.

The objective is:

\[
\text{Minimize }\sum_i P_i a_i,
\]

where P_i is tract population (`E_TOTPOP`) and a_i is walking distance in meters to the nearest reachable selected property. Select exactly p distinct properties. When distances tie, use ascending `GISPROPNUM` for the reported assignment.

**SOURCE SUPPORT NEEDED:** A standard facility-location textbook or original p-median methods paper supporting the population-weighted distance objective and uncapacitated formulation.

## 3. Model B: population with additional SVI priority

Keep everything in Model A unchanged except the tract weights:

**Weight = Population × (1 + α × SVI)**

Use `RPL_THEMES` as SVI and **α = 1** for the primary comparison. Model B minimizes the sum of these weights multiplied by assigned walking distances.

Population remains central. SVI adds priority to residents in higher-ranked tracts; it does not replace population. For equal populations, higher SVI means greater distance priority. A small high-SVI tract does not automatically outweigh a much larger low-SVI tract.

| α | Plain-language meaning |
|---|---|
| 0 | SVI has no additional effect; this is Model A's weighting structure. |
| 0.5 | Vulnerability has a modest additional influence; per-resident multipliers range from 1 to 1.5. |
| **1** | **Primary assumption: multipliers range from 1 to 2. SVI=1 receives twice the per-resident weight of SVI=0.** |
| 2 | Stronger sensitivity case; multipliers range from 1 to 3. |

**α=1 is not scientifically proven to be the correct value.** It is a transparent planning assumption checked against weaker and stronger alternatives. The linear formula is retained because it is understandable, gradual, and bounded. More complex transformations are unnecessary for this midterm.

The source ranks are New York State percentiles. They express relative community vulnerability, not measured ratios of emergency need. Model B does not guarantee improvement for every high-SVI tract or directly minimize inequality.

**SOURCE SUPPORT NEEDED:** CDC/ATSDR documentation explaining `RPL_THEMES` and state percentile ranks; peer-reviewed vulnerability-sensitive facility-location or humanitarian logistics research supporting additional vulnerability priority. Such sources can support the approach without validating this particular α value.

## 4. Computational pilot and baseline exploration

**After approval, first run one Model A pilot at p=20.** This is a computational check, not a commitment to use 20 for the final maps. Check that exactly 20 properties are selected, all modeled tracts receive reachable service, outputs can be independently reconstructed, and memory use and runtime are manageable. Record actual memory use and runtime.

Only after the pilot passes, complete Model A at **p = 5, 10, 40, 80**, reusing the p=20 result. The exploratory baseline therefore has five distinct runs, not six.

The grid **5, 10, 20, 40, 80** is a reasonable small starting set within 431 candidates: it spans sparse to denser configurations and increases approximately by doubling. It is a practical exploration design, not an empirically established optimum range or an estimate of how many CDPs NYC needs. Check that each count permits full reachable service; the matrix has two demand-bearing network components, so selected facilities must collectively cover all tracts.

Plot Model A's population-weighted mean distance against p. Because intervals differ, also calculate the mean-distance reduction divided by the number of additional facilities between adjacent scenarios. Look for where additional facilities begin producing smaller improvements. Do not force an elbow if the curve has none, and do not interpret poor-quality unfinished solves as evidence about the curve.

If the pilot is computationally difficult or does not produce a verifiable feasible solution, report the issue before launching the batch. Do not silently prune candidates or finite pairs, change the cohort, or substitute a different problem.

## 5. Selecting the main comparison and map scenarios

Use **three main p values by default**, chosen from the feasible baseline grid after inspecting its curve:

- A low count representing the sparse end of the explored range.
- A middle count near the clearest transition to smaller marginal improvements.
- A higher count representing the denser end of the explored range.

Normally the low and high scenarios will be 5 and 80 if both are feasible. Select the middle from 10, 20, or 40 based on the curve. If no transition is clear, use 20 as a transparent fallback and state that no clear elbow was observed. Use the selected middle scenario for detailed mapping.

Record and obtain project-lead approval of the selected counts and map case **before examining Model B results**. Select for analytical coverage and interpretability, not for the largest apparent equity effect. Do not prespecify p=40 as the main map. A fourth comparison count is optional only if it adds an important part of the baseline curve and time permits.

## 6. Primary evaluation metrics and interpretation

For every solution, recompute each tract's distance to its nearest reachable selected property. Use actual population weights for evaluation in both models, even though Model B uses additional SVI weights for optimization.

| Primary metric | Meaning |
|---|---|
| Population-weighted mean walking distance | Total population × distance divided by total modeled population. |
| Population-weighted median | Distance at or below which 50% of modeled residents are represented. |
| Population-weighted 90th percentile | Distance at or below which 90% of modeled residents are represented. |
| High-SVI population-weighted mean | The same mean restricted to the subgroup in Section 7. |
| Population within distance bands | Percent within 500, 1,000, and 2,000 meters, for all modeled residents and the high-SVI subgroup. |
| Facility changes | Number replaced and replacement share: (p minus shared properties) divided by p. |

For weighted percentiles, sort tract distances and take the smallest distance where cumulative population reaches the relevant percentage. Treat every resident of a tract as sharing its modeled origin distance; these are not observed individual journeys.

The bands are descriptive distance benchmarks, not official emergency-access standards or universal walking times. Also report the worst-served tract's distance, GEOID, borough, population, and SVI as a diagnostic, rather than a main conclusion. Shared facility count provides an understandable overlap measure; Jaccard similarity is optional and not required for the midterm.

At the same p, report:

- **Aggregate efficiency cost:** Model B mean minus Model A mean, in meters and as a percentage of Model A's mean.
- **High-SVI access improvement:** Model A high-SVI mean minus Model B high-SVI mean, in meters and as a percentage of Model A's high-SVI mean.
- **Coverage change:** Model B coverage minus Model A coverage, in percentage points.

Positive values in the first two measures respectively indicate an efficiency cost and a high-SVI improvement. Preserve negative changes rather than describing every result as an improvement. Do not compare the models' differently weighted objective totals as if they were the same accessibility measure.

Translate the hypotheses into observable outcomes: count how many sites change, whether high-SVI average distance falls, what aggregate cost accompanies that change, and whether the pattern differs across p. There is no prespecified claim that any one-site change is substantively important; interpret location changes alongside accessibility effects. Use descriptive comparisons, not invented statistical-significance thresholds. Small differences from unfinished solves require cautious interpretation.

## 7. One high-SVI subgroup

Use **SVI >= 0.75** and label it:

> Modeled tracts at or above the 75th percentile of New York State SVI.

This uses the existing source percentile rather than creating a cutoff from the NYC sample. It need not include exactly 25% of modeled NYC tracts or residents. Fix membership before optimization, include ties at 0.75, and report its tract count and population. Use population weights within this subgroup. Additional subgroup definitions are deferred.

**SOURCE SUPPORT NEEDED:** Official CDC/ATSDR SVI documentation supporting the interpretation of state ranks. Present 0.75 as the study's transparent evaluation choice, not a validated emergency-need threshold.

## 8. Disconnected pairs: a required rule

**If a tract and candidate park are disconnected in the approved pedestrian network, that assignment is not allowed in the optimization.** Create assignments only for finite matrix pairs. Never replace infinity with an arbitrary large walking distance.

Every modeled tract must still receive service from a reachable selected facility. A configuration that leaves a tract without such a facility is infeasible; the tract must not be dropped. Preserve directed costs. If the solver stops without a solution, distinguish a time limit from proven infeasibility.

## 9. Small midterm package and solver reporting

Use a standard MILP solver; retain the proposed Python/SciPy–HiGHS approach. Start with a **10-minute time limit per run and a 0.1% relative gap target**. Use the pilot to judge practicality. If the direct formulation is too difficult, report that before changing the method or expanding the computing budget.

Record whether a solution is proven optimal, within the requested gap tolerance, or stopped early with a feasible solution and remaining gap. A gap describes remaining optimization uncertainty, not statistical confidence. Never call an unfinished solution proven optimal. Report time limits and failures honestly.

**Default run accounting:**

| Stage | Distinct runs |
|---|---:|
| Model A pilot and complete five-count baseline | 5 |
| Model B, α=1, at three selected counts | 3 |
| Model B, α=0.5 and α=2, at the selected middle count | 2 |
| **Total, including exploration** | **10** |

The main three A/B comparisons plus two α checks comprise **eight substantive comparison/sensitivity runs**, with Model A results reused from exploration. A fourth selected count would make ten comparison/sensitivity runs and **11 total runs including exploration**; obtain approval for that optional addition. α=0 is already represented by Model A and requires no duplicate run.

Minimum deliverables are the baseline curve; a three-count A/B metrics table; an α sensitivity table; matched selected-facility maps at the middle count; and a tract distance-change map at that count. Use consistent scales and identify excluded areas. Explain exclusions, proxy access points, equal-capability assumptions, and other preliminary limitations.

**SOURCE SUPPORT NEEDED:** Official solver documentation for the MILP approach, stopping status, time limit, and gap reporting. These settings are computational choices, not scientific thresholds.

## 10. Validation and reproducibility

Before presenting results, confirm:

- Exactly p distinct facilities are selected.
- Every modeled tract is assigned to a selected reachable facility, using only finite matrix pairs.
- Independently recomputed nearest-selected distances and population-weighted objectives match reported outputs.
- Model A and Model B retain identical cohorts, candidates, distances, population totals, and string identifiers.
- α=0 gives Model A's weighting structure; verify this directly without a duplicate optimization.
- Input matrix version and checksum remain unchanged.

Keep a readable record of parameters, solver/package versions, solve status and gap, runtime, selected facilities, tract assignments, metrics, and output filenames. Another student or instructor should be able to reconstruct what was run.

Use the approved matrix SHA-256: `c49693f7130f5b5d036b0606a590aa1b1939a38bcda0f1b379bfc36496200729`. Preserve source data, matrices, and earlier evidence. Save future results separately and document approved decisions. No commit or push is authorized by this memo.

## 11. Things I absolutely need to understand and defend

- **What p-median does:** chooses a fixed number of locations to reduce weighted total travel distance; it does not guarantee short trips for everyone.
- **Why population is a weight:** a long trip affecting more residents contributes more to the modeled burden.
- **How SVI changes Model B:** it adds distance priority for residents of more vulnerable tracts while retaining population.
- **What α means:** it controls the strength of that added priority; α=1 is a tested assumption, not an established truth.
- **Why A/B use the same universe:** changes should reflect the objective rather than different people, sites, or routes.
- **How disconnections work:** unreachable assignments are forbidden, and every included tract must still be served.
- **Why examine several p values:** accessibility and the tradeoff may change as more facilities are allowed.
- **How the tradeoff is evaluated:** compare ordinary population-weighted accessibility with high-SVI accessibility at the same p, reporting meters, percentages, and site changes.

## 12. Things intentionally deferred

Defer expanded p/α grids, nonlinear weighting, additional SVI subgroups, detailed borough and inequality measures, alternative/near-optimal facility stability, extensive synthetic solver tests, and advanced numerical analysis unless an actual problem makes a check necessary now. Also defer conservative-routing, single-access, acreage, and origin sensitivities; reconsideration of held-out tracts and no-proxy properties; and capacity or operational feasibility models. Any future spatial comparison needs approved inputs and the same universe within its own A/B pair.

The next research step is to locate legitimate sources for the flagged methodological concepts. The source flags identify research needs; they do not claim that literature establishes the chosen α, p grid, or practical distance bands.

## Project-lead decisions still required before Codex runs the model

1. Approve Model A, linear Model B with primary α=1 and α=0.5/2 checks, the SVI >= 0.75 subgroup, and the stated evaluation metrics.
2. Authorize the Model A p=20 pilot and, if it passes, completion of the five-count Model A baseline under the stated solver limits.
3. After reviewing that baseline, approve three main p counts and the middle map/sensitivity case before Model B runs. A fourth count requires explicit approval and acknowledgement of the extra run.
4. Authorize the remaining Model B runs after that selection, preserving the approved universe and disconnected-pair rule. If computational difficulties arise, require a report before any shortcut or problem change.