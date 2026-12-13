# Project documentation

The [final tables](submission/tables/final/) report the best solutions found in 1,000 starts per model at 5, 20 and 80 sites. Use these results for the final 80-site comparison. The [midterm materials](submission/) retain the original 12-start results.

- [Modeling decisions](modeling/execution_decisions_2026-10-28.md) and [experiment configuration](modeling/experiment_config.json)
- [Spatial configuration](midterm_spatial_configuration_2026-10-25.json), [cleaning decisions](cleaning_decisions.json), and [artifact registry](current_artifacts.json)
- [Modeling code](../src/models/) and [Python 3.12 modeling requirements](../requirements-modeling.txt)

## Data and walking distances

[Source files](../data/raw/) include the 2022 CDC/ATSDR SVI state extract, NYC census tracts, Parks properties and Walk-to-a-Park service areas. The service areas are polygons and were never used as entrances. The [prepared data](../data/interim/core_66d52f0a53d01ca6/) include the NYC tract–SVI join and Parks attributes before site screening.

The [walking matrix](../outputs/approved_midterm_matrix_2026-10-25/) contains distances in meters. Its [row and column indexes](../outputs/approved_midterm_matrix_2026-10-25/tables/) use GEOID and park_property_id (GISPROPNUM), respectively. Positive infinity marks a disconnected pair. To read the matrix from the project root, run the following in Python.

```python
import numpy as np

with np.load("outputs/approved_midterm_matrix_2026-10-25/preliminary_walking_distance_m.npz") as data:
    distances = data["distance_m"]
    tracts, parks = data["GEOID"], data["GISPROPNUM"]
```

The [network snapshot](../data/interim/osm_snapshot_20261018T174221Z/network_metadata.json) used for routing is dated October 18, 2026 at 17:42:21 UTC. Files in `data/raw/osm/` document the earlier acquisition. Large graphs, full network responses and the local acquisition log are omitted. The checksum inventories cover the full local archive. Network data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.

## Reproduction

The [search configuration](modeling/search_config.json) records the seeds and checksums. The matrix can be inspected directly from a clone. Rebuilding routes requires the archived network. Rerunning the full analysis also requires the original runs in `outputs/modeling_2026-10-28/` and the local validation files referenced by the integration and modeling records.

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
