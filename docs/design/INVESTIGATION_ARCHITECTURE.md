# Investigation platform architecture proposal

Status: Proposed under [RFC 0001](../rfcs/0001-admin-investigation-platform.md). The current runtime remains the static architecture described in [ARCHITECTURE.md](../ARCHITECTURE.md).

## Components and deployment

Use a modular application before introducing independent microservices. Proposed stack: React and TypeScript for the new case workspace, a Python FastAPI service for case contracts and deterministic analysis, and PostgreSQL for the private workspace. The existing Python content-validation tooling remains useful. These are proposed implementation choices; select and lock supported dependency versions in the setup PR.

React provides reusable interactive components and shared state, while FastAPI provides typed request validation and OpenAPI contracts. These capabilities suit a case workspace and its evidence contracts; they do not require rewriting the current academy immediately. [React documentation](https://react.dev/learn), [FastAPI features](https://fastapi.tiangolo.com/features/).

```mermaid
flowchart LR
  A[Public synthetic demo] --> P[Versioned investigation packs]
  B[Private case workspace] --> C[Authenticated case API]
  C --> D[Deterministic investigation engine]
  P --> D
  C --> E[PostgreSQL case records and jobs]
  C --> F[Private evidence storage]
  C --> G[Optional read-only collectors]
  G --> H[Microsoft services]
  C --> I[Optional AI explanation adapter]
  D --> J[Findings and handoff export]
```

The first slice ships the browser workspace, pure TypeScript case contract and synthetic fixtures. The server implements the same versioned JSON contract later; shared fixtures check parity rather than maintaining two unrelated reasoning systems. Run reviewed pack rules declaratively: conditions, evidence requirements and transitions are data, not executable plugin code.

For the private pilot, serve the web application and API from the same HTTPS origin behind an organization's reverse proxy. Package web/API, worker and database for self-hosting. Run bounded import/collection jobs with a database-backed job table and a worker process; do not introduce a separate message broker until capacity requires it. The public demo is a separate build with private API and collector features absent.

## Case and evidence contracts

| Record | Required fields and rules |
|---|---|
| Case | ID, organization, owner, members, mode, workload, topology, impact, status, pack ID/version, revision and UTC timestamps |
| Evidence artifact | Case ID, kind, source, observed interval, collected time, timezone, query scope, declared completeness, redaction state, content hash and parser version |
| Observation | Artifact/field reference, normalized value, source attribution, quality and contradiction/supersession links |
| Hypothesis | Pack rule ID, state, supporting observations, counterevidence and missing prerequisites |
| Finding | Claim type, explanation, evidence references, limitations and applicable source references |
| Action plan | Owner, prerequisites, proposed manual steps, expected impact, approval reference, rollback and verification criteria |
| Case event | Actor, organization, case, action, revision, timestamp and metadata without secret or raw evidence payloads |

Case states are draft, investigating, waiting for evidence, ready for handoff, awaiting external change, verifying, resolved and closed. An API can reject invalid transitions. Resolution requires a recorded verification result; closure of an unresolved case requires an explicit reason and unresolved-handoff label. A changed or withdrawn observation invalidates affected findings and verification; it does not silently rewrite history.

Use optimistic concurrency with a case revision or ETag. A stale edit returns a conflict with the latest revision. Collector submissions use idempotency keys. A retry may add a new attempt event but must not duplicate the evidence artifact or findings.

## Proposed API boundary

| Endpoint | Contract |
|---|---|
| `POST /api/v1/cases` | Create a case in an allowed mode with a reviewed pack version |
| `GET /api/v1/cases/{id}` | Return case state only after organization and case-membership authorization |
| `PATCH /api/v1/cases/{id}` | Validate editable fields and expected revision |
| `POST /api/v1/cases/{id}/evidence` | Accept a bounded structured payload; reject unsupported formats and secrets before persistence |
| `POST /api/v1/cases/{id}/evaluate` | Evaluate the pinned pack deterministically against valid observations |
| `POST /api/v1/cases/{id}/collections` | Request an allowlisted, bounded diagnostic capability; never accept a shell command or arbitrary URL |
| `GET /api/v1/jobs/{id}` | Return only jobs belonging to the authorized case and organization |
| `POST /api/v1/cases/{id}/export` | Build a redaction-reviewed Markdown or JSON export |
| `DELETE /api/v1/cases/{id}` | Authorized deletion job with documented backup and audit retention behavior |

CSRF protection applies to cookie-authenticated mutations, including collection and export requests. Default CORS is same-origin only. Reject overlarge input before parsing. Initial private import limits proposed for testing: 1 MiB per JSON/CSV file, 1,000 records, 10,000 characters for an NDR excerpt; no archives, Office files or arbitrary binaries. CSV is treated as data and exported values cannot become spreadsheet formulas. Strict schemas reject unknown evidence kinds; malformed input must not reach the reasoning engine.

## Identity and authorization

The first private deployment belongs to one configured organization. Authenticate private users with Microsoft Entra OIDC using a supported Microsoft authentication library, authorization code flow and PKCE as applicable to the client. Validate issuer, audience, state, nonce and the configured organization. Keep provider tokens server-side; the browser receives a secure HttpOnly session cookie. [Microsoft identity platform guidance](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow).

Workspace roles are learner, investigator, reviewer and workspace administrator. Case membership controls access within the organization. Learner level and UI view are not authorization roles. Every query, job, export and evidence request enforces organization and case access; possession of a case ID is insufficient. PostgreSQL row policies can provide defense in depth, with a non-owner application role and explicit policy tests; they do not replace API checks. [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).

Platform sign-in and Graph diagnostic consent are separate. Signing in must not automatically grant diagnostic scopes. Request a capability only when an administrator selects it and sees its purpose, scope, prerequisites and data destination. Begin with delegated permissions and bounded, user-initiated collection. Application permissions and unattended collection need a separate RFC and threat model.

## Connector boundaries

| Capability | Initial source and constraints |
|---|---|
| Service health | Graph v1.0 `admin/serviceAnnouncement/healthOverviews`; documented permission `ServiceHealth.Read.All`; display collection time and service scope |
| Sign-in evidence | Graph v1.0 `auditLogs/signIns`; documented `AuditLog.Read.All` plus supported user role. Applied CA data may be omitted without additional permissions/roles; omission is unknown, not proof no policy applied |
| Exchange trace | Start with operator-collected, minimized `Get-MessageTraceV2` exports. Exchange roles and module availability are separate from Graph consent. No backend remote PowerShell runner in the pilot |
| Teams access | Start with structured identity, membership, client and service-health evidence. Add individual live capabilities only after their exact API, permissions and licensing have been reviewed |

Sources checked 2026-12-01: [Graph health](https://learn.microsoft.com/en-us/graph/api/serviceannouncement-list-healthoverviews?view=graph-rest-1.0), [Graph sign-ins](https://learn.microsoft.com/en-us/graph/api/signin-list?view=graph-rest-1.0), [Exchange trace](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-messagetracev2?view=exchange-ps). Recheck them during connector implementation. No broad directory or policy write scope is part of this proposal.

A capability manifest declares environment, endpoint, allowed method, roles/scopes, maximum time window/result count, request timeout, output schema and version. The server binds organization context from the validated session, not a client-supplied tenant ID. Restrict endpoints and pagination URLs to configured Microsoft hosts and supported cloud/environment. Apply bounded retries, honor throttling and show partial results, permission denial and retention gaps explicitly. A Graph GET-only restriction is necessary but does not make collected data nonsensitive.

## Evidence privacy and retention

Synthetic practice works without transmitting evidence. Private evidence stays in the operator's configured deployment. Begin with manually reviewed structured fields and synthetic or pseudonymized identifiers. Redaction is a review aid, not a guarantee: display what will be saved before submission, reject known secret patterns and never claim all PII can be automatically removed.

Raw artifacts are optional. Proposed private defaults: discard raw import bytes immediately after successful normalization; retain minimized case data for 30 days after closure, with organization-configurable shorter periods and an explicit deletion action. A pilot cannot launch until active storage, logs, exports, backups and restore behavior have documented retention and deletion tests. Downloaded exports are controlled by the downloader after delivery. Retain only the minimum audit metadata under the organization's separately configured audit policy.

Encrypt database/evidence storage and backups; obtain secrets from deployment secret storage; keep tokens, raw logs and evidence out of application logs and analytics. Queue records reference protected artifacts rather than copying their bodies. The organization must know which operators can access the installation and backups. Do not claim a regulated compliance certification.

## Optional AI boundary

Keep AI off by default, including in private workspaces. Before any external request, show the model/provider, selected case fields, redacted payload preview and cost limit; require an authorized user action. No automatic fallback to a different provider or model. Use only the selected payload, not the full case, raw artifacts, tokens or hidden student answers.

Treat evidence and retrieved documents as untrusted content. Enforce typed output, citation existence and evidence-reference validation. The model has no collector, command-execution or permission-management tools. A timeout or unavailable model leaves deterministic investigation and export fully operational. Deterministic rubric criteria remain visible even if optional interview feedback uses a model.

## Repository evolution and operations

Proposed directories: `apps/workspace/`, `services/api/`, `services/worker/`, `contracts/`, `investigation-packs/`, `fixtures/investigations/` and `deploy/`. Keep the existing root static app until migration gates pass. Add adapters for existing scenario IDs and module progress; retain legacy schema v1 until packs reach parity. Do not edit generated `guided/cases.js` by hand.

CI adds schema and state-transition tests, fixture-based diagnosis regression, authorization and isolation tests, import limits, job retry behavior and browser journeys. Release checks include dependency/license review, database migrations with backup/restore rehearsal, accessibility and documented operating limits. Measure API failures, queue delay, collector failures and model cost with payload-free telemetry. No uptime SLA or hosting price is promised before a pilot establishes an operating baseline.
