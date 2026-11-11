# Efficiency and Equity in Potential Commodity Distribution Point Placement in New York City

**DATA 698 capstone.** Start with the [November 11 midterm paper](docs/submission/Midterm_Paper_2026-11-11.docx). The [slide deck](docs/submission/Midterm_Presentation_2026-11-11.pptx), [proposal](docs/submission/Proposal.docx), and [supporting tables](docs/submission/tables/) are together in **docs/submission/**.

The study compares population-weighted and vulnerability-sensitive placement using the same 2,226 tracts, 8,594,727 residents, 431 candidate Parks properties, and directed walking distances. With 20 facilities, the vulnerability-sensitive solution shortens the high-SVI population mean by 19.62 m while increasing the overall population mean by 0.31 m. The high-SVI mean worsens slightly at five facilities.

## Code and supporting material

- [Model implementation](src/models/pmedian.py) and [experiment runner](src/models/run_experiments.py).
- [Data preparation](src/data/) and [spatial analysis](src/analysis/).
- [Methodology, inputs and reproducibility](docs/README.md).
