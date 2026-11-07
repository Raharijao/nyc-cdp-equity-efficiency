# Revised midterm submission files

Use the files marked **REVISED_2026-11-07** for the current submission. The paper is 12 pages including references; the research walkthrough is two pages. The pre-remediation files are preserved under `pre_remediation/` and at their original October 28 project location.

`IMPLEMENTATION_REPORT.md` records all changes, evidence paths, and integrity confirmations. `tables/` holds presentation-only CSVs. `evidence/` contains read-only audit results and preservation manifests. No model code, selected facilities, assignments, or distance matrices were changed. No optimization was run.

## Reproduce the document revision

From the project root, use a Python environment with python-docx, NumPy, and pypdf. Do not invoke the modeling entry point for these reporting changes.

```powershell
python docs/midterm_remediation_2026-11-07/source/audit_repository.py --repo . --out docs/midterm_remediation_2026-11-07/evidence
python docs/midterm_remediation_2026-11-07/source/revise_documents.py --repo . --out docs/midterm_remediation_2026-11-07
```

The revision source opens the preserved original Word document, retains its styles and unchanged narrative, applies the specified edits, and regenerates changed tables from existing full-precision CSVs. It leaves the original delivery folder intact. The walkthrough is regenerated in its existing style as a research narrative.

On this Windows host, rendering used Microsoft Word in the background because the packaged LibreOffice renderer could not find `soffice.exe`. With Word, pywin32, and pypdfium2 installed:

```powershell
python docs/midterm_remediation_2026-11-07/source/render_documents.py --out docs/midterm_remediation_2026-11-07 --qa work/midterm_remediation_render
python docs/midterm_remediation_2026-11-07/source/final_verification.py --repo . --out docs/midterm_remediation_2026-11-07 --qa docs/midterm_remediation_2026-11-07/evidence
```

Rendering replaces only the revised PDFs. Inspect every rendered page after future document edits. The saved `evidence/render_summary.json` documents the delivered page counts. The four presentation CSVs reflect new numbering and rounding; original modeling tables retain their historical names, conventions, and full precision.

The audit's preservation baseline intentionally excludes this new delivery folder and the appended remediation note in the decision log. It covers 187 existing scientific and original-deliverable files. A future intended change to one of those files should trigger an integrity failure rather than silently reset the baseline.
