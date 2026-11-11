# Project documentation

The [submission folder](submission/) contains the November 11 paper, proposal, revised presentation, and four supporting tables.

- [Modeling decisions](modeling/execution_decisions_2026-10-28.md) and [experiment configuration](modeling/experiment_config.json)
- [Spatial configuration](midterm_spatial_configuration_2026-10-25.json), [cleaning decisions](cleaning_decisions.json), and [artifact registry](current_artifacts.json)
- [Modeling code](../src/models/) and [Python 3.12 modeling requirements](../requirements-modeling.txt)

## Reproduction

Run `python src/models/run_modeling.py` from the project root with the frozen inputs and local provenance files in place. A clone alone does not include them. The approved matrix is in `outputs/approved_midterm_matrix_2026-10-25/`; model results are in `outputs/modeling_2026-10-28/`.

## Why small network components were reviewed

The [origin review rule](../src/analysis/propose_origin_component_rule.py) flagged components with at most two nodes. For 3–20 nodes it also required a footprint diagonal of at most 400 m, at most 1,500 m of physical non-loop edges, only local pedestrian or service ways, and no through street. The size limits covered the compact fragments observed during review. A flag prompted inspection; it did not remove paths or move an origin. Six origin corrections followed this rule and two were reviewed individually.
