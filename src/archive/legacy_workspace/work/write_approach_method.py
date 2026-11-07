from pathlib import Path
p=Path('outputs/approach_a_spatial_qa_2026-10-19/methodology_PROVISIONAL.md')
p.write_text('''# Provisional Approach A spatial QA — 2026-10-19

The project lead approved shortest walking-network distance to Parks property boundaries through validated OSM pedestrian crossing proxies, and a conservative single-access sensitivity. EPSG:32618 (meters) is approved for working QA. Interpretation of the source CSV coordinates as EPSG:4326 remains a separately flagged provenance assumption.

## Scope and protected inputs

All 2,061 unique property IDs form an access-method QA superset, not a candidate universe. No category filter is approved. Area counts use reported ACRES as total property acreage, never usable CDP area or capacity. The 14 invalid original geometries are held out of proxy construction; their existing repair proposals and maps are reused without acceptance. All 2,325 tracts remain, including zero-population, missing-rank and unmatched records. No origin method or final common cohort is approved.

The October 18 single-response frozen graph remains fixed. The checksummed GeoPackage mirror supplies spatial geometry and topology, with node/edge counts and reciprocal arcs checked against the frozen metadata. For sample routing, a shortest-edge undirected view is valid only after reciprocal directed edges and lengths pass; parallel edges retain the shortest original edge index. This does not introduce a new connection. Connected components include isolated nodes. Component counts are descriptive; actual origin/proxy memberships determine reachability.

## Conservative boundary proxy test

Enumerate intersections between existing edge linework and valid original property boundaries. Keep the exact property identifier. Boundary line overlaps, touches, ambiguous inside/outside transitions, road or mixed-highway geometry, cycleways lacking explicit foot permission, grade-separated edges, and nearby ambiguous barriers require review. Explicit restrictions or locked nearby nodes reject a crossing. Dedicated pedestrian highways are footway, path, pedestrian and steps; cycleways require explicit permission. Simplified tag lists are evaluated conservatively.

Interior crossings require an actual outside-to-inside transition on the same line. At endpoints, an existing shared graph node must have both inside and outside dedicated-pedestrian continuations. Mere geometric proximity never establishes a connection. Numerical implementation tolerances are 0.05 m for endpoint identification, 0.03 m boundary-clearance ambiguity, 0.5 m line endpoint alignment, 1 m transition samples, and 2 m for conservative nearby frozen node-tag evidence. These are diagnostic tests, not approved origin-snap acceptance thresholds.

Additional entrance, gate, barrier, lock and restriction evidence comes only from streaming the archived response. Absence of a tag is not proof that there is no fence, gate, restriction or grade issue. The archived highway response is not a complete fence/building inventory. A PROVISIONAL_QA_PASS is a computational screen, not an official entrance or a field validation. Sample maps require visual review; unobserved barriers and property-specific permission remain limitations. An entrance tag increases evidence tier but never overrides a restriction.

## Edge anchoring and distance

An interior boundary proxy uses only its own frozen edge endpoints. Offsets equal the frozen edge length multiplied by the projected geometry station fraction. The proportional-length approximation is documented; graph nodes and edges are not split or modified. At an existing shared node the offset is zero. Never snap a boundary crossing to an unrelated nearby road, bridge or disconnected node.

Multi-access sample distance is the minimum of existing network distance to each eligible same-edge anchor plus its nonnegative same-edge offset. A property remains one facility; multiple proxies never connect components through the property. This measures access to its boundary, not to an interior distribution station.

Single-access sensitivity fixes one proxy per property by entrance/gate evidence tier, larger frozen component size, then stable u/v/key/station order. It is independent of demand and route costs. The largest-component preference is an explicit diagnostic selection convention, not a final approved entrance policy. Multi-access cost must not exceed the single-access cost when both are finite.

## Origin comparison and sample routes

Reuse existing largest-component point-on-surface coordinates and compare projected whole-tract centroids. Report polygon containment, part count and largest-part share, displacement, nearest graph node and component, and 100/250 m snap review flags. Those flags are inherited diagnostic cutoffs, not approved acceptance rules. No automatic replacement occurs. Nearest-node displacement is straight distance and is not a validated pedestrian connector; it is excluded from sample network costs.

Select north/south property examples per borough with provisional origins on the same component. Sample selection is demonstrative, never representative accessibility inference. Include disconnected-origin cases and a Staten Island/mainland negative control. Sample routes do not form a tract-to-candidate cost matrix. All no-path cases retain explicit status, with no artificial connection, silent dropping or fabricated finite penalty.

## Validation gates before a final cost matrix

Approve category/jurisdiction/total-property acreage eligibility; review geometry repairs or explicit exclusions; verify source CRS provenance; approve origins and actual origin-to-network access rules; validate property proxies and choose final aggregation/single-access conventions; settle common-cohort and missing-rank treatment; resolve disconnected demand/candidate policies; investigate long snaps, detours and no-path cases under the approved universe; require auditable finite-cost/reachability gates without silent omissions. No optimization is authorized.
''',encoding='utf-8')
