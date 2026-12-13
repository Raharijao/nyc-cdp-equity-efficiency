# Project documentation

The [final tables](submission/tables/final/) report the best solutions found in 1,000 starts per model at 5, 20 and 80 sites. Use these results for the final 80-site comparison. The [midterm materials](submission/) retain the original 12-start results.

- [Modeling decisions](modeling/execution_decisions_2026-10-28.md) and [experiment configuration](modeling/experiment_config.json)
- [Spatial configuration](midterm_spatial_configuration_2026-10-25.json), [cleaning decisions](cleaning_decisions.json), and [artifact registry](current_artifacts.json)
- [Modeling code](../src/models/) and [Python 3.12 modeling requirements](../requirements-modeling.txt)

## Reproduction

The [search configuration](modeling/search_config.json) records the seeds and checksums. Reproduction requires the local walking matrix and index files in `outputs/approved_midterm_matrix_2026-10-25/`, the original runs in `outputs/modeling_2026-10-28/`, and the source files and checksums referenced by the integration and modeling records. These inputs are excluded from Git.

Run from the project root with Python 3.12 and `requirements-modeling.txt` installed.

```sh
python src/models/final_search.py benchmark
python src/models/final_search.py search --starts 1000 --workers 6
python src/models/final_evaluation.py
python src/models/final_figures.py
```

`acreage_sensitivity.py` runs the separate two-acre check. `freeze_analysis.py` prepares the final tables and figures from the saved analysis, including its local summary and verification records.

## Why small network components were reviewed

The [origin review rule](../src/analysis/propose_origin_component_rule.py) flagged components with at most two nodes. For 3–20 nodes it also required a footprint diagonal of at most 400 m, at most 1,500 m of physical non-loop edges, only local pedestrian or service ways, and no through street. The size limits covered the compact fragments observed during review. A flag prompted inspection; it did not remove paths or move an origin. Six origin corrections followed this rule and two were reviewed individually.
