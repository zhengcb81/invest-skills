# JSON schemas

These Draft 2020-12 schemas document structural contracts for artifact (`2.0`/`2.1`), revenue-reference (`1.1`/`1.2`), financial, valuation, SOTP, and company-manifest JSON. Under R7 and Wave D3, `invest-artifact-2.1.schema.json` treats `compliance_receipt`, `publication_receipt`, `workflow_compliance_receipt`, and non-snapshot `source.capture` ceremony fields as optional while retaining required content hashes and snapshot bindings (`captured_date`, `snapshot_sha256`) when a capture is supplied.

Runtime validators remain authoritative for constraints JSON Schema cannot express: hashes, formulas, dimension algebra, scenario lineage, period ordering, evidence coverage, accounting identities, secret-field rejection, and deterministic semantic recomputation.

The release gate validates every schema against the Draft 2020-12 meta-schema. Examples and Wave D3 minimal artifacts are validated structurally and executed through the runtime in tests.
