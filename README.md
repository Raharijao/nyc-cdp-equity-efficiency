# NYC CDP Equity and Efficiency

DATA 698 capstone comparing population-weighted and vulnerability-sensitive placement of hypothetical Commodity Distribution Points in New York City.

## Current submission

The [revised midterm package](docs/midterm_remediation_2026-11-07/README.md) is the current submission, revised November 7, 2026.

- [Paper PDF](docs/midterm_remediation_2026-11-07/DATA_698_Midterm_Paper_REVISED_2026-11-07.pdf) and [editable Word paper](docs/midterm_remediation_2026-11-07/DATA_698_Midterm_Paper_REVISED_2026-11-07.docx): 12 pages, six tables, three figures, and references.
- [Research and code walkthrough](docs/midterm_remediation_2026-11-07/DATA_698_Walkthrough_REVISED_2026-11-07.md): seven segments for an approximately ten-minute discussion.
- [Remediation report](docs/midterm_remediation_2026-11-07/IMPLEMENTATION_REPORT.md): verified candidate screening, NTA methodology, matrix feasibility, and preservation checks.
- [Documentation index](docs/README.md): current decisions, implementation history, source references, and earlier drafts.

## Research status

Ten completed scientific specifications use the same 2,226 census tracts, 8,594,727 modeled residents, 431 candidate Parks properties, and frozen directed pedestrian-distance matrix. Model A uses population; Model B uses population multiplied by (1 + alpha × SVI). Baseline facility counts are 5, 10, 20, 40, and 80; primary comparisons use 5, 20, and 80, with alpha sensitivity at 20.

Solutions are validated multi-start one-swap local optima, not certified global optima. At 20 sites, aggregate mean accessibility is essentially unchanged while high-SVI mean distance is about 20 m shorter under B. The unfavorable high-SVI result at five sites and geographic winners and losers remain disclosed. These are hypothetical candidates, not official NYCEM sites or operational recommendations.

No optimization was rerun during November 7 reporting remediation or repository consolidation. The accepted data, network, matrix, solutions, assignments, and historical execution evidence remain intact.

## Repository layout

| Location | Purpose |
|---|---|
| `docs/midterm_remediation_2026-11-07/` | Current submission, presentation tables, audit evidence, and document regeneration sources |
| `docs/midterm_paper_2026-10-28/` | Canonical original paper and walkthrough |
| `docs/references/` | Proposal, integration plan, and supplied decisions |
| `docs/modeling/` | Experiment configuration and execution decisions |
| `docs/archive/` | Historical navigation snapshots |
| `src/data/` | Cleaning, intake, source provenance, and frozen-network QA |
| `src/analysis/` | Spatial preparation, access proxies, exception review, and matrix construction |
| `src/models/` | Existing p-median heuristic, experiments, independent reporting, and exact-pilot code |
| `src/archive/` | Historical helpers; not the active pipeline |
| `data/` | Local immutable raw inputs and derived data; excluded from Git |
| `outputs/` | Local dated scientific evidence and results; excluded from Git |
| `work/` | Local scratch files; excluded from Git |

## Reproduction and environment

Use Python 3.12. `requirements.txt` records spatial dependencies, `requirements-diagnostics.txt` supports diagnostics, and `requirements-modeling.txt` records the modeling stack. The recorded scientific execution environment is local at `outputs/modeling_2026-10-28/environment.json`.

The accepted inputs are local under `outputs/approved_midterm_matrix_2026-10-25/`; model results are under `outputs/modeling_2026-10-28/`. A Git clone alone does not contain these data packages. Read the [artifact registry](docs/current_artifacts.json), [decision log](docs/decision_log.md), and [pipeline index](docs/project_file_index.md) before attempting any reproduction. Do not rerun historical scripts or optimization merely to regenerate the paper.

For reporting-only regeneration, follow the [submission package instructions](docs/midterm_remediation_2026-11-07/README.md). GEOIDs remain strings, disconnected matrix pairs remain positive infinity, and the original data are immutable.

## Git tracking and data attribution

GitHub contains project code, decisions, reference documents, and the current and original midterm deliverables. Raw data, large network files, binary matrices, bulk scientific outputs, environments, credentials, and redundant backup copies remain excluded. Local backups are retained; the original October 28 documents are the canonical version tracked once. See the [tracking review](docs/git_tracking_review.md).

Keep the repository's existing visibility. OpenStreetMap data are attributed to OpenStreetMap contributors under the Open Database License. Source-specific documentation and provenance remain in the local data archive and project manifests.
