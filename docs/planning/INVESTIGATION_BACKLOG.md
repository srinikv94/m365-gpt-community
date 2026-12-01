# Investigation platform phased backlog

Status: Proposed sequencing under [RFC 0001](../rfcs/0001-admin-investigation-platform.md). This is an ordered delivery plan; it does not promise calendar dates or imply that capabilities are already implemented.

## Phase gates

| Phase | Working deliverable | Exit gate |
|---|---|---|
| A | Complete synthetic Exchange investigation | Intake → evidence → justified finding → verification/escalation → persisted case and export; EX01–EX16 applicable to browser mode pass |
| B | Private single-organization case workspace | Authentication, authorization, protected persistence, imports, concurrency, deletion and recovery tested; pilot runbook complete |
| C | Entra and Teams investigation packs | Each has reviewed evidence contracts, counterexamples, scenario assessment and complete handoff; migration regression remains green |
| D | Optional live read-only diagnostics | Capability manifests, permission review, tenant binding, throttling, audit and failure behavior tested against a dedicated authorized test tenant |
| E | Optional AI explanations and assessments | Off-by-default consent, payload preview, citation validation, cost ceiling, prompt-injection tests and no-model parity |
| F | Broader operations platform | Assessed need for posture reports, more workloads, case collaboration and reusable expert packs; independent scope and release gates |

Phase C can begin after A's pack contract stabilizes. Phase D depends on B and a reviewed workload capability, not on AI. E depends on deterministic evaluation and private data handling and never blocks the free practice path. F is a product expansion, not an excuse to delay a complete first workflow.

## Reviewable work items

Relative sizes are planning estimates: S = focused change, M = several components, L = integration with several review concerns. No people are assigned by this proposal.

| ID | Work item | Size | Depends on | Acceptance |
|---|---|---|---|---|
| A01 | Case/evidence JSON schemas and pack v2 contract | M | RFC review | Unknown/absent/failed distinct; finding references validated; schema migration and EX fixtures documented |
| A02 | New workspace shell and accessibility patterns | M | A01 | Guided/expert views share one state; old app reachable; keyboard/error/mobile behaviors tested |
| A03 | Structured intake and synthetic evidence review | M | A01, A02 | UTC/original timezone, query scope and parser corrections retained; EX01, EX04–EX06, EX15 pass |
| A04 | Deterministic hypothesis and finding engine | L | A01 | EX01–EX09, EX13–EX14 pass; no inferred facts without provenance; changes invalidate dependent results |
| A05 | Local case persistence and handoff export | M | A03, A04 | Save/reload, versioned JSON round trip and readable redaction-reviewed Markdown; EX12, EX16 pass |
| A06 | Manual plan, verification and closure | M | A04, A05 | EX10–EX11 pass; no automatic change path; unresolved closure requires reason |
| A07 | Guided practice and visible scoring rubric | M | A03–A06 | Assessment dimensions, critical-error retry and expert explanation work; answer hidden before submission |
| A08 | End-to-end acceptance and legacy regression | M | A02–A07 | All applicable EX fixtures plus original validation; keyboard/phone journey and no-model operation pass |
| B01 | Private API contracts and persistence migrations | L | A01, A05 | API/schema parity fixtures; revisions, idempotency and case-event history tested |
| B02 | Entra sign-in and workspace authorization | L | B01 | Organization/member checks on every case/artifact/job/export; denied cross-case and cross-org tests |
| B03 | Protected structured imports and retention | L | B01, B02 | Limits, secret rejection, redaction review, storage/backup deletion behavior and log exclusions tested |
| B04 | Private deployment and recovery runbook | M | B01–B03 | Same-origin HTTPS, secrets, backup/restore rehearsal, upgrades and rollback documented |
| B05 | Representative-operator pilot | M | A08, B04 | At least four of five operators complete accurate handoff unaided; record measured failures and improvements |
| C01 | Entra sign-in and Conditional Access pack | L | A08 | Missing CA fields, unavailable logs, wrong event, non-policy failures and licensing limits cannot become false diagnoses |
| C02 | Teams access and membership pack | L | A08, C01 | Distinguish identity, membership, policy, client and service-health evidence; verified scope and escalation supported |
| C03 | Migrate content and preserve learning progress | M | A08, C01, C02 | Stable IDs/adapter, existing OneDrive scenario and all legacy areas retained; coverage labels honest |
| D01 | Capability manifest and bounded collection jobs | L | B04, relevant C item | Approved operations only; no arbitrary commands/URLs; explicit consent, retry/throttle and audit tests |
| D02 | Service-health read-only collector | M | D01 | Scoped Graph v1.0 results, freshness and failure/partial states; no advisory-to-root-cause leap |
| D03 | Sign-in evidence collector | L | D01, C01 | Roles/scopes, omitted CA fields, retention gaps and tenant binding validated in authorized test environment |
| D04 | Exchange collection decision record | M | D01 | Choose reviewed export-based collection or separately reviewed adapter; Graph sign-in does not imply Exchange access |
| E01 | Model adapter and explicit data boundary | M | A08, B03 | Provider/payload/cost approval, schema validation, cancellation and no silent fallback |
| E02 | Retrieval and explanation evaluation | L | E01 | Every material claim links to supplied evidence or reviewed source; missing citations rejected; core works without model |
| E03 | Optional interview feedback | M | A07, E02 | Visible rubric, evidence of scoring rationale, learner consent and correction/appeal path; no claimed certification |

Suggested contributor disciplines: frontend/accessibility for A02–A03; workload engineers for A04 and C packs; backend engineers for B/D; identity/security reviewers for B02–B04/D/E01; technical writers and support engineers for fixtures and handoff quality. A role in this table is a needed review discipline, not an assigned person or a granted permission.

## First implementation PR

Start with A01: versioned case/evidence schemas, the first Exchange synthetic fixtures and deterministic rule contracts, plus tests for missing, contradictory and failed evidence. It should not introduce deployment infrastructure, tenant consent or a model API. This establishes what the future tool must prove before UI or AI can make a finding look persuasive.

Next, A02 and A03 make those contracts visible in a working workspace. A04 and A05 connect evidence to reasoning and handoff. A06–A08 complete the usable product slice before more workloads are advertised.

## Review and release policy

Each PR names its backlog IDs, tests, visible behavior, migration impact and remaining limits. Author signed-off commits under the existing DCO. Keep content, schema/runtime and deployment changes separately reviewable. Sensitive identity/collector changes need appropriate independent review under the project's contribution rules.

Public RFC discussion must remain open for at least seven days before an architecture decision is merged. Record accepted choices and objections in `docs/decisions/`. Publishing a new preview, hosting a private pilot, granting tenant consent and merging into deployed main each remain separate actions; this proposal authorizes none of them by itself.

Do not open every table row as a public issue automatically. After the RFC decision, create the next phase's issues with full acceptance criteria and appropriate labels. This keeps the backlog ordered and avoids a large set of speculative tasks.

## Decisions to settle before later gates

Before B: pilot organization, operator group, retention policy, hosting region, infrastructure owner and budget. Before D: dedicated test tenant, allowed capabilities, exact Microsoft permissions/roles/licensing, consent owner and review process. Before E: acceptable data destination, provider/model choice, budget ceiling and evaluation corpus. These decisions do not block synthetic A01–A08.
