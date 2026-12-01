# Synthetic investigation contract foundation

This implements the first foundation item A01 from the [platform proposal](https://github.com/srinikv94/m365-gpt-community/pull/2). It defines what a synthetic case and its proposed findings must contain before a future workspace can display them. It does not generate a diagnosis, run a command, collect tenant evidence, call a model or change the existing app.

## What is implemented

- Four local JSON Schema 2020-12 resources: shared definitions, evidence v1, case v1 and pack v2.
- A reviewed Exchange rule contract with four bounded claim templates: unknown scope, matched remote rejection, empty trace query and failed trace diagnostic.
- Seven synthetic case fixtures covering the contract-level aspects of EX01, EX02, EX04, EX05, EX06, EX07 and EX13.
- Python validation of schemas, local references, provenance, timestamps, payload integrity, matching samples, rule prerequisites and finding wording.
- Negative regression tests for unsupported conclusions, stale or withdrawn observations, contradictory evidence, malformed input and missing references.

The new pack schema is version 2 to distinguish it from the legacy guided scenario schema version 1. The case and evidence formats are new contract families, each starting at version 1. The existing `incidents/*.json` and generated `guided/cases.js` are unchanged and remain supported by their original validator.

## Run the examples

From the repository root, preferably in a Python virtual environment:

```sh
python -m pip install -r requirements-dev.txt
python scripts/validate_investigations.py
python scripts/validate_investigations.py --case fixtures/investigations/exchange/ex02.case.json
python -m unittest discover -s tests -v
```

After installation, validation uses bundled schemas, rule contracts and fixtures without network or model access. The schema IDs are local `urn:` identifiers; validation does not retrieve documentation URLs or remote schema references. CI installs the pinned validator and runs these checks.

## Case and evidence rules

All current cases must use `mode: practice`; private and connected modes are rejected. Evidence sources must be labeled `synthetic_fixture`. This describes the allowed test data; labels alone do not sanitize or prove the authenticity of data. Do not submit real incidents to these fixtures or public repository tools.

`available`, `empty`, `failed`, `unavailable` and `unknown` are distinct evidence states. Non-available evidence has a null payload; a failed diagnostic must include a typed error. A payload observation cannot be made from a failed or empty diagnostic. A missing field is not automatically null or false. Operator reports remain user-attributed assertions.

An observation references a field on its evidence artifact and must exactly match that value. A finding references usable observations and a pinned rule. Its statement, claim type, source IDs and required follow-up must match the reviewed rule. All required predicates must be satisfied. Extraneous support, absent references, duplicate IDs, disputed/withdrawn observations and contradictory evidence cannot silently establish an observed fact.

The sample remote-boundary fact requires matching NDR and trace payloads, recorded rejection status, a common sample ID and message ID, and a trace interval covering the NDR event. It says only that the supplied sample records remote-boundary rejection; it explicitly leaves the remote cause unestablished. An NDR code, unrelated advisory, permission failure or empty query cannot satisfy that rule.

Payload hashes use SHA-256 of UTF-8 JSON with sorted keys, no extra separators and non-ASCII characters preserved. `investigation.contracts.content_hash` provides the exact implementation. The hash detects payload changes within a record, not malicious fabrication or source authenticity. Callers must not treat successful validation as proof that entered evidence is true.

Dates are validated UTC timestamps ending in `Z`. Original-timezone UI support is a later intake task; the current fixtures are canonical UTC. Collection cannot precede observation or follow the case revision, and scope intervals must be ordered. A cloud-only case rejects evidence labeled as originating on premises.

## Pack trust and schema boundary

Packs are reviewed repository content, not user-uploaded executable plugins. Predicates are data: evidence kind, field path and an expected primitive value. There is no expression evaluator, dynamic import, command field or dispatch mechanism. The validator checks proposed findings against the supplied pack; it does not independently determine whether every rule should have produced a finding. An otherwise valid case can have no findings.

JSON Schema handles shape and types. Python adds relationships and invariants JSON Schema does not express here. A browser or another language implementation must implement these semantic checks too, using the same fixtures; schema validation alone is not equivalent to this validator. No cross-language parity is claimed yet.

The bounded file loader rejects inputs over 1 MiB, duplicate JSON properties, invalid UTF-8, non-finite numbers and excessive nesting. Structured record limits are stricter than those general file limits. Errors report a field path and constraint category without echoing evidence text. This is a practice contract loader, not a completed private-upload security boundary or a PII detector.

## What comes next

The case workspace, parsers for authentic exports, persistence UI, comprehensive hypothesis evaluation, plan/verification workflow, assessment, private authorization and read-only collectors remain separate backlog items. A01 checks candidate findings; A04 will decide which findings apply. The seven fixture cases are not a claim that all EX01–EX16 end-to-end acceptance scenarios have shipped.

This branch contains no deployment, permission or application-runtime changes. The draft can be reviewed while the architecture RFC remains open; merging material architecture decisions still follows repository governance.
