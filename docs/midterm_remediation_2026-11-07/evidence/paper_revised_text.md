Efficiency and Equity in Potential Commodity Distribution Point Placement in New York City
David
DATA 698 Senior Research Project
Midterm Paper | October 28, 2026
1 Introduction
The placement of emergency commodity pickup sites determines part of the travel burden residents face when normal supply chains fail. This study compares two ways of prioritizing that burden in New York City: minimizing population-weighted pedestrian distance and adding census-tract social vulnerability to the population weights. Across the completed scenarios, vulnerability weighting changes some potential sites at small aggregate distance costs. Benefits for the high-vulnerability subgroup depend on facility count, however, and average improvements coexist with substantial local losses.
Commodity Distribution Points (CDPs) provide life-sustaining goods directly to the public following an emergency. NYC Emergency Management (NYCEM, 2015) documented an exercise with NYC Parks at Kaiser Park and Utopia Playground and described pedestrian and vehicle distribution formats. A 2026 distribution-program job posting also identifies accessibility and vulnerable residents as planning concerns (NYCEM, 2026). These sources motivate a resident-facing accessibility analysis; they do not establish the current locations or readiness of the research candidates examined here.
The research question is: “Using publicly available NYC data, how does incorporating census-tract social vulnerability into facility-location models change the recommended placement of potential Commodity Distribution Points and the tradeoff between overall accessibility and access for socially vulnerable communities?”
The comparison holds the modeled tracts, population estimates, candidate properties, pedestrian network, and facility counts constant. Only demand weights change between Model A and Model B. The analysis covers 2,226 tracts and 8,594,727 residents in the five boroughs, using 431 routable Parks-derived properties. It evaluates hypothetical public pickup locations rather than NYCEM’s actual distribution network. Distances represent network access from tract origin nodes to computationally validated property-crossing proxies, measured in meters.
The contribution is a controlled NYC application of established location-allocation methods. Ten scientific specifications have been completed, and all reported solutions passed independent feasibility, assignment, objective, and one-facility-swap checks. They remain multi-start heuristic solutions without global optimality certificates. The preliminary findings therefore describe the configurations identified and their distributional consequences, while reserving operational recommendations and stronger solution-quality claims for further research.
2 Literature and analytical expectations
Median-location models provide an established framework for distributing facilities over a demand network. Hakimi (1965) generalized the weighted graph median to multiple centers, providing an early foundation for the p-median problem. In the present application, p is the number of hypothetical CDPs and tract population measures demand. A population-weighted distance objective values a given distance reduction more when it affects more residents. This defines aggregate efficiency within the model; it does not determine whose travel burden should receive extra priority.
Marcelin et al. (2016) linked p-median optimization and GIS to compare hurricane-relief accessibility for older adults and the general population in Leon County, Florida. Their results showed that changing the demographic representation of demand can alter facility layouts and access burdens. That precedent supports examining population composition rather than assuming that the configuration preferred for total population adequately serves each subgroup. Its Florida case and travel measures do not supply effect sizes, site counts, or walking standards for New York City.
Social vulnerability supplies a separate rationale for prioritization. Flanagan et al. (2011) developed a tract-level index for emergency management and considered its application to Hurricane Katrina. Their work connects socioeconomic and demographic conditions with unequal ability to anticipate, withstand, and recover from hazards. Using such an index in siting analysis makes the priority explicit, but an area score cannot identify the needs or mobility of every individual resident. The original index and later CDC releases also differ in variables and construction; this project uses the documented 2022 release.
Alem et al. (2021) incorporated a Social Vulnerability Index into a humanitarian supply-chain optimization model addressing location, capacity, prepositioning, procurement, and relief flows in Brazil. Their study supports the broader idea of directing scarce resources toward more vulnerable communities. It does not validate the particular CDC measure or linear multiplier used here. The present uncapacitated access model is narrower: it changes relative distance priorities without estimating commodity requirements, supply flows, or service capacity.
These studies motivate three empirical questions. Does vulnerability weighting change selected properties? Does it improve the mean modeled distance of a predefined high-SVI subgroup, and at what aggregate population cost? Does that relationship depend on the number of available facilities? The proposal anticipated potential subgroup benefits, but the completed comparisons must evaluate that expectation rather than presume it. In particular, continuous vulnerability weighting across all tracts need not optimize the mean of a subgroup defined by a cutoff.
The original contribution is consequently the NYC comparison over a common, auditable input universe, together with tract-level and geographic interpretation. No new location model or vulnerability index is proposed. Equity is operationalized as additional priority in the objective and evaluated through several outcomes; it is not established by a single average, by a changed park, or by a lower differently weighted objective.
3 Data and modeled population
The study is a spatial planning analysis using 2020-based census tracts across all five boroughs. Tract geography comes from NYC Department of City Planning (NYC DCP, n.d.). Records are integrated using string-valued 11-digit tract identifiers so that geographic keys remain consistent. Population is E_TOTPOP from the 2022 CDC/ATSDR SVI database, based on 2018–2022 ACS estimates. The overall RPL_THEMES measure is a New York State-relative percentile rank, with larger values indicating greater relative vulnerability (CDC/ATSDR, 2024).
Table 1. Frozen midterm universe and population exclusions
Source: Author’s analysis of the frozen October 25 matrix package and October 28 modeling tables. Exclusion categories are mutually exclusive. The four origin/access holds account for 11,576 residents; Sea Gate is separate.
High SVI defines an evaluation subgroup: tracts with RPL_THEMES ≥ 0.75, at or above the 75th percentile of the New York State-relative ranking. It includes 963 tracts and 4,101,777 residents (47.72% of modeled population). It does not identify NYC’s highest-vulnerability quartile. The cutoff is researcher-selected, and neither SVI nor its multiplier is a ratio of emergency commodity need.
All 2,325 master rows remain preserved. The common comparison excludes 99 rows, representing 27,740 known residents plus one unmatched row of unknown population. Eleven populated tracts lack usable vulnerability ranks and are excluded from both models without imputation. The modeled total therefore represents the defined cohort rather than every NYC resident.
4 Candidate sites and pedestrian representation
Potential sites come from NYC Parks Properties Map (NYC Parks, n.d.). Its 2,061 source records represent 2,061 unique GISPROPNUM properties and geometry rows; none were merged or dissolved. Fourteen reviewed geometry repairs were applied to analysis copies while originals were preserved. Table 2 summarizes the implemented screen; category, subcategory, retirement, and jurisdiction decisions were evaluated together before the acreage test.
Table 2. Verified candidate screening sequence
The one-acre minimum is a researcher-selected screening rule intended to remove very small properties from the candidate universe. It does not establish that one acre of total property area is operationally sufficient for a Commodity Distribution Point, or that NYCEM uses this threshold. The 198 eligible no-proxy properties remain outside the routable set. Source: property-level screening and repair records, October 25 integration outputs.
Routing uses archived October 18, 2026 OpenStreetMap pedestrian data under its open database license (OpenStreetMap contributors, n.d.). Explicit pedestrian prohibitions and applicable private-access restrictions were excluded. Some conditional or ambiguous access cases remained in the primary study policy; their retention does not verify public access. Directed distances use the frozen network edge lengths.
Demand origins were selected independently of candidate reachability. A point on the largest tract polygon was matched to an eligible retained network node inside that polygon. The 250 m limit is a researcher-selected tolerance limiting displacement of that representative point solely to reach an acceptable network node, not an external pedestrian-access standard. Eight reviewed alternatives were retained. Three origin-envelope cases and one local access-gap case remain temporary exclusions, alongside the separate Sea Gate hold; these do not establish physical unreachability.
Property access is represented by computational boundary-crossing proxies, not verified operational entrances. Routing uses the minimum directed network distance over all validated proxies for a property; one is displayed on maps for clarity. Origin displacement is not added as an assumed walkable connector. Edge-offset and proxy-generation details remain in the repository.
The frozen matrix has 827,895 finite pairs and 131,511 disconnected pairs. Median tract distance to the nearest candidate is about 566 m and the maximum about 6,681 m before fixed-p selection. These are modeled pedestrian-network meters from retained nodes to access proxies, not observed walking times or complete doorstep journeys.
5 Location models and experimental design
Let i index modeled tracts, j index candidate properties, Pᵢ denote E_TOTPOP, Sᵢ denote RPL_THEMES, and dᵢⱼ denote directed network distance in meters. Let E contain only finite tract–property pairs. Binary yⱼ indicates an open facility, and xᵢⱼ indicates an assignment. The common uncapacitated formulation is:



Continuous assignment variables suffice for the benchmark formulation because facilities are uncapacitated and equally capable. For fixed selected sites, assigning each tract to its nearest reachable selected property minimizes its contribution; reported assignments use one property per tract. Exact distance ties are resolved by ascending GISPROPNUM. No assignment variable is created for a disconnected pair, and infinity is never replaced by a fabricated large cost.

Model A minimizes population-weighted distance. In Model B, α determines how strongly vulnerability changes relative priority through Pᵢ(1 + αSᵢ). The main interpretable scenario is α = 1; 0.5 and 2 represent weaker and stronger assumptions. None is empirically calibrated or uniquely correct. At α = 0, the weights reproduce Model A, so the baseline is reused.
The validated pedestrian-distance matrix contains separate mainland and Staten Island components. At least one selected site in each component is therefore required to serve every modeled tract. This reflects network feasibility rather than a borough quota; disconnected assignments remain forbidden.
The baseline was evaluated at p = 5, 10, 20, 40, and 80 to examine accessibility across increasingly dense hypothetical facility scenarios. Detailed A/B comparisons focus on p = 5, 20, and 80 as sparse, intermediate, and dense cases. These exploratory counts do not establish how many CDPs NYC should activate.
The design contains ten unique completed scientific specifications: five A baselines, three primary B comparisons at p = 5, 20, and 80, and two additional coefficient sensitivities at p = 20. The reused pilot and α = 0 baseline do not create additional scientific runs.
6 Computation validation and evaluation
Reported solutions use 12 starting configurations. The search considers replacing one selected facility with one unselected candidate, accepts an improving feasible replacement, and stops when no improving single replacement remains within numerical tolerance. All 431 candidates and all finite pairs are retained. The resulting solutions are one-swap local optima, not certified global optima; improvements involving multiple simultaneous replacements may remain possible.
All ten reported solutions were independently checked for facility count, reachable assignments, nearest selected facilities, objective calculations, outcome metrics, and one-facility-swap local optimality. These checks verify the saved results and the stated local stopping condition. Initialization details, acceleration, synthetic tests, and reproduction records remain available in repository documentation.
Both models are evaluated using actual population Pᵢ, rather than Model B’s modified optimization weights. If aᵢ is the nearest selected distance, overall mean distance is ΣᵢPᵢaᵢ / ΣᵢPᵢ. The high-SVI mean applies the same formula to Sᵢ ≥ 0.75. Weighted median and P90 are the smallest ordered distances at which cumulative population reaches 50% and 90%. Every resident inherits the tract’s modeled origin distance; these distributions are not observed individual journeys.
Coverage is the population share represented within 500, 1,000, or 2,000 m. These are descriptive bands, not official NYCEM service standards. A 5-km band is retained only as a long-tail diagnostic for sparse scenarios. Site replacement share is (p minus shared properties) / p.
Tract results inherit NTA2020 and NTAName from NYC DCP’s New York City Census Tracts (2020 US Census) export archived October 18, 2026, whose associated metadata identifies edition 26B (May 19, 2026). Membership is retained by GEOID, not assigned by a new spatial join. Each modeled tract has one source NTA; no boundary-mismatch allocation is performed. B − A changes are aggregated by borough and NTAName using E_TOTPOP weights. These summaries remain descriptive. The historical CSV download receipt is unavailable, so the precise export edition cannot be independently certified.
Distance change is consistently Model B minus Model A, for overall and high-SVI means, individual tracts, and NTA summaries. Negative values indicate shorter modeled distance, positive values longer distance, and zero unchanged distance. Optimization totals with different weights are not compared as common-scale accessibility outcomes. These descriptive comparisons do not establish causal effects or statistical significance.
7 Preliminary results across facility counts
Model A’s population-weighted mean falls monotonically across the tested counts: 4,316.22 m at p = 5; 3,001.30 m at 10; 1,972.95 m at 20; 1,419.92 m at 40; and 1,029.27 m at 80. The endpoint reduction is 76.15%. Figure 1 shows that the early count increases yield much larger mean reductions per added facility than the later increases.

Figure 1. Model A accessibility and marginal reductions. Left: ordinary population-weighted mean pedestrian distance in kilometers. Right: mean-distance reduction in meters per added facility over each interval. Orange rings mark the A/B comparison counts. All points are the best validated 12-start heuristic solutions identified, not a certified global frontier. Source: Author’s analysis, October 28 outputs.
The mean reduction per additional facility is 262.98 m between 5 and 10 sites, 102.83 m between 10 and 20, 27.65 m between 20 and 40, and 9.77 m between 40 and 80. These unequal intervals make the per-facility measure more informative than the total change alone. The pattern supports diminishing marginal accessibility returns within the tested scenarios; it does not identify a uniquely preferred count without budget, capacity, or service requirements.
Under Model A, 2-km coverage rises from 22.62% at p = 5 to 57.13% at p = 20 and 93.90% at p = 80. The corresponding weighted P90 distances are about 7,712, 3,549, and 1,804 m. At p = 5, only 65.7% are represented within 5 km, illustrating the sparse-case tail. These changes describe the modeled distance distribution rather than just its mean.
Tail diagnostics remain necessary. The worst-served tract at p = 20 is Staten Island GEOID 36085024402, with 5,000 residents and SVI 0.1488, assigned 9,403.77 m to property R017 in both models. At p = 80, maximum distance remains 6,681.43 m in both. These are verified distances in the candidate-network model, not evidence that the neighborhoods lack every real-world relief option.
8 Population and vulnerability comparisons
Table 3. Primary paired comparisons using ordinary population weights
Note: A uses population weights; B uses α = 1 during optimization. All changes are B − A: negative means shorter distance. One-decimal displays use full-precision saved results before rounding and do not imply geographic or global-optimization certainty. Source: paired comparison CSV.
At p = 5, Model B increases overall mean distance by about 1.6 m and high-SVI mean distance by 3.2 m. The unfavorable subgroup result remains important. Model B weights all tracts continuously rather than directly minimizing the mean of the threshold-defined high-SVI population; a lower B-weighted objective need not improve that subgroup metric.
At p = 20, aggregate population-weighted mean accessibility is essentially unchanged in the solutions found, while the high-SVI population experiences an approximately 20 m reduction in mean modeled distance under Model B. The calculated B − A differences are +0.3 m overall and −19.6 m for high SVI. At p = 80 they are +2.1 m and −34.5 m, respectively. Displayed precision does not establish an operational cost of prioritizing vulnerability; heuristic approximation and access assumptions remain relevant.
Table 4. Population coverage at p = 20 in percent
Source: Author’s analysis. Bands are descriptive, and high SVI uses New York State RPL_THEMES ≥ 0.75. At 2 km the increase is 0.23 percentage points overall and 1.31 points for high-SVI residents.
The p = 20 population-weighted median decreases from about 1,797 to 1,788 m while P90 rises from about 3,549 to 3,554 m. Thus means, medians, tails, and coverage do not move uniformly. At p = 80, high-SVI 1-km coverage rises from 57.13% to 61.01%, while overall 2-km coverage slightly declines. No single statistic captures the redistribution.
9 Site changes and local redistribution
At p = 20, the solutions share 19 properties. Model A selects Saratoga Park (B079), while Model B instead selects Lincoln Terrace / Arthur S. Somers Park (B054), both in Brooklyn. One potential CDP is replaced, or 5% of the selected set. Figure 2 situates that swap within the otherwise shared five-borough configuration.

Figure 2. Potential CDP properties at p = 20. Left: population-only Model A. Right: Model B with α = 1. Circles identify shared properties; triangles identify the differing Brooklyn properties. One validated crossing proxy per property is displayed, while routing uses all validated proxies. Gray tracts are excluded. Scale bars are kilometers; working coordinates are EPSG:32618. Sources: Author’s analysis of NYC DCP, NYC Parks, and © OpenStreetMap contributors data. Sites are hypothetical and access points are not verified entrances.
The geographic consequences exceed the very small citywide mean change. Across all modeled residents, 2.72% have shorter distances, 2.97% longer distances, and 94.31% unchanged distances. Among high-SVI residents the corresponding shares are 4.49%, 3.00%, and 92.52%; rounding may prevent percentages summing exactly to 100. Thirty-one high-SVI tracts worsen. Most residents are unaffected, and gains are not shared by every tract receiving additional vulnerability priority.
Because the models have no capacity constraints, these changes arise through site selection and nearest-property assignment rather than congestion relief or increased throughput. The site swap describes the best sets found under the searches performed; it is not an instruction to move an actual NYCEM facility.
10 Geographic winners and losers

Figure 3. Tract distance change at p = 20 and α = 1, in meters. Model B minus A is negative for shorter access (blue) and positive for longer access (red). Thin outlines identify high-SVI tracts; gray denotes exclusions. Source: Author’s analysis of NYC DCP, NYC Parks, and © OpenStreetMap contributors data. Distances are origin-node-to-crossing-proxy costs.
Table 5. Selected NTA summaries of the p = 20 redistribution
Source: Author’s descriptive NTA summary. Values are population-weighted changes among modeled tracts, not changes for every resident or an alternative optimization unit.
Mapped gains around East Flatbush and southern Crown Heights coexist with losses farther north. Large local changes offset in the citywide mean; the patterns are descriptive rather than causal.
11 Sensitivity discussion and final project work
Table 6. Weight sensitivity at p = 20
Source: Author’s sensitivity CSV and saved selected sets. α = 0 reuses A. All three tested positive coefficients identify the same best set; this is limited empirical stability across these searches, not proof of stability for every weight or global optimum.
The research question has a conditional answer. Adding tract vulnerability priority changes potential site selection and redistributes accessibility, with lower high-SVI mean distances at p = 20 and 80 and a slight increase at p = 5. Aggregate costs are small in the reported solutions, but a citywide average obscures who gains and loses. The proposal’s expectation of subgroup benefits is supported in two tested comparisons and contradicted in the sparse case. The effect therefore depends on the facility budget and the evaluation measure.
These results support explicit discussion of planning priorities rather than a claim that weighting alone achieves equitable access. A continuous objective trades burdens across tracts and may worsen access for some high-SVI communities. Site overlap, coverage, and the spatial change map supply information that an objective total omits. The analysis identifies a practical tension for further study: whether benefits for some vulnerable populations justify losses elsewhere under a restricted candidate supply.
Three limitations bound interpretation. First, the heuristic solutions have no certified global gap, and near-best sets can differ. An exact MILP pilot did not produce a feasible incumbent or useful bound within its allocated run time. It therefore provides neither a global-optimality benchmark nor evidence of infeasibility (SciPy developers, n.d.). Second, the restricted candidate set, total-acreage screen, origin tolerance, and access proxies limit geographic interpretation. Third, exclusions and missing ranks restrict population coverage. SVI and ACS source uncertainty was not propagated into confidence intervals.
The model also treats all facilities as equally capable and uncapacitated. It does not represent staffing, inventories, truck logistics, opening decisions, queues, disaster traffic, hazard damage, or real-time relief. A long normal-network pedestrian distance does not predict an individual’s travel time or an operational response outcome. No location is designated or certified by this analysis.
Final-project priorities are to revisit the four origin/access holds and Sea Gate, investigate missing ranks and no-proxy properties, and strengthen solution-quality assessment while preserving the baseline. Population robustness using 2020–2024 ACS and broader spatial and access-policy sensitivities remain deferred. Expanded inputs should be versioned; stronger siting guidance requires further checks and operational evidence.
References
Alem, D., Bonilla-Londono, H. F., Barbosa-Povoa, A. P., Relvas, S., Ferreira, D., & Moreno, A. (2021). Building disaster preparedness and response capacity in humanitarian supply chains using the Social Vulnerability Index. European Journal of Operational Research, 292(1), 250–275. doi: 10.1016/j.ejor.2020.10.016
Centers for Disease Control and Prevention / Agency for Toxic Substances and Disease Registry. (2024). CDC/ATSDR Social Vulnerability Index 2022 documentation [Technical documentation and data dictionary]. Source
Flanagan, B. E., Gregory, E. W., Hallisey, E. J., Heitgerd, J. L., & Lewis, B. (2011). A social vulnerability index for disaster management. Journal of Homeland Security and Emergency Management, 8(1), Article 3. doi: 10.2202/1547-7355.1792
Hakimi, S. L. (1965). Optimum distribution of switching centers in a communication network and some related graph theoretic problems. Operations Research, 13(3), 462–475. doi: 10.1287/opre.13.3.462
Marcelin, J. M., Horner, M. W., Ozguven, E. E., & Kocatepe, A. (2016). How does accessibility to post-disaster relief compare between the aging and the general population? A spatial network optimization analysis of hurricane relief facility locations. International Journal of Disaster Risk Reduction, 15, 61–72. doi: 10.1016/j.ijdrr.2015.12.006
New York City Department of City Planning. (n.d.). 2020 Census Tracts [Data set]. NYC Open Data. Source
New York City Department of Parks & Recreation. (n.d.). Parks Properties Map [Data set]. NYC Open Data. Source
New York City Emergency Management. (2015, April 28). NYC Emergency Management conducts exercise to test City’s commodity distribution plan. Source
New York City Emergency Management. (2026, August 20). Distribution program manager [Job posting]. City of New York Jobs. Source
OpenStreetMap contributors. (n.d.). OpenStreetMap [Data set]. Copyright and license. Network snapshot used in this study: October 18, 2026. Source
SciPy developers. (n.d.). scipy.optimize.milp. SciPy v1.15.2 manual. Source
Measure
Count
Master tract rows
2,325
Modeled tracts / residents
2,226 / 8,594,727
High-SVI tracts / residents
963 / 4,101,777
Eligible / routable Parks properties
629 / 431
Eligible properties lacking a validated proxy
198
Distance matrix dimensions
2,226 × 431
Finite / forbidden disconnected pairs
827,895 / 131,511
Excluded rows / known excluded residents
99 / 27,740
Origin-envelope exclusions: tracts / residents
3 / 5,685
Local access-gap exclusion: tracts / residents
1 / 5,891
Sea Gate hold: tracts / residents
1 / 5,269
Missing SVI rank: tracts / residents
11 / 10,895
Zero population: tracts / residents
82 / 0
Unmatched row / population
1 / Unknown
Screening rule
Rationale
Properties removed
Properties remaining
Identity mapping
One GISPROPNUM per property
0
2,061
Combined attribute rules
Retain allowed category and jurisdiction combinations
1,116
945
At least one acre
Remove very small properties
316
629
Validated access proxy
Require a computational pedestrian connection
198
431
p
Overall mean m
A → B
High-SVI mean m
A → B
Change B − A m
Overall / high SVI
Sites replaced
5
4,316.2 →
4,317.8
4,161.3 →
4,164.6
+1.6 / +3.2
1 of 5
20
1,973.0 →
1,973.3
1,758.8 →
1,739.2
+0.3 / −19.6
1 of 20
80
1,029.3 →
1,031.4
942.6 →
908.1
+2.1 / −34.5
5 of 80
Distance band
All A
All B
High SVI A
High SVI B
≤500 m
8.72
8.86
10.06
10.42
≤1,000 m
23.55
23.70
24.49
25.52
≤2,000 m
57.13
57.36
63.76
65.07
Neighborhood Tabulation Area
Mean B − A m
East Flatbush-Remsen Village
−1,361.8
East Flatbush-Rugby
−1,191.5
Crown Heights (South)
−881.0
Bushwick (East)
+1,999.0
Bedford-Stuyvesant (East)
+801.4
Ocean Hill
+550.4
α
Overall mean m
High-SVI mean m
Sites differing from A
0.0
1,973.0
1,758.8
0
0.5
1,973.3
1,739.2
1
1.0
1,973.3
1,739.2
1
2.0
1,973.3
1,739.2
1