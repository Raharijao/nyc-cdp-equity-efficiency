from pathlib import Path
p=Path('outputs/approach_a_spatial_qa_2026-10-19/methodology_PROVISIONAL.md')
s=p.read_text(encoding='utf-8')
s+='''
## Whole-route permission and inside-property checks

The frozen query excluded foot=no and access=private in its main filter, but did not universally exclude foot=private. The graph inventory contains 498 directed arcs exactly foot=private and 11,880 arcs flagged for foot/access restriction review, with potential pedestrian overrides preserved. No flagged restricted edges occur in the ten sampled shortest graph paths. A project-approved restriction/override routing-view policy is required before the final matrix; the archive is not changed.

Two samples have a diagnostic origin or network origin inside the target property. Bronx_1 has both inside X308; NO_PATH_36005012300 has its diagnostic origin inside X305 but its nearest graph node outside, on a disconnected two-node component. This illustrates that a point-on-surface and nearest-node snap alone do not validate origin access. Boundary-proxy costs are retained explicitly for QA; no zero-cost convention or alternative origin is silently chosen.

## Reproduce from the project root

Use the project Python dependencies plus requirements-diagnostics.txt. Run these sequentially, with a provisional output directory:

```powershell
python src/analysis/approach_a_spatial_qa.py --root . --out outputs/approach_a_spatial_qa_2026-10-19
python src/analysis/audit_approach_routes.py --root . --out outputs/approach_a_spatial_qa_2026-10-19
python src/analysis/finish_approach_a.py --root . --out outputs/approach_a_spatial_qa_2026-10-19
```

The original geometry-repair maps and prepared origin coordinates are reused from the earlier integration diagnostics. These scripts do not download, clean raw inputs, choose eligibility or produce a matrix. Software versions and script hashes are in software_provenance.json. Geometry/header reads assert the frozen GeoPackage declaration in the packaging validation. All protected raw/prepared/frozen checksums pass before and after processing.
'''
p.write_text(s,encoding='utf-8')
p=Path('outputs/approach_a_spatial_qa_2026-10-19/implementation_report.md');s=p.read_text(encoding='utf-8');s=s.replace('Component count alone is not failure.','Component count alone is not failure. Two sample origins lie within their target property; one snaps outside to a disconnected component, requiring origin/access interpretation review.');p.write_text(s,encoding='utf-8')
