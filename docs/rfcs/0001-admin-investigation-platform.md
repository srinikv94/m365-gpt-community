# M365 GPT investigation platform proposal

Status: Draft for community review

Date: 2026-12-01

Audience: working Microsoft 365 administrators from L1 through L4, and new learners

## Proposed product

Build an investigation workspace that turns symptoms and evidence into justified next steps, verification and a reusable incident record. The first complete workflow investigates external email delivery failures. Entra sign-in and Conditional Access, then Teams access, follow using the same case engine.

An administrator must be able to explain what is known, why a hypothesis remains plausible, what evidence is missing and who should act next. A learner must be able to practice those same decisions with synthetic evidence and feedback. Neither workflow should depend on a model inventing a convincing answer.

This is a proposal for a new application, not a description of the current static alpha. The existing academy and guided scenarios remain available throughout migration. The light-theme proposal in PR #1 is independent and can be reviewed separately.

## Users and levels of guidance

| User | Default experience | Useful outcome |
|---|---|---|
| New learner | Synthetic cases, terminology, worked evidence and feedback | Explain why the next diagnostic is appropriate |
| L1 support | Structured intake, impact checks and evidence checklist | Accurate incident record and escalation handoff |
| L2 administrator | Workload detail, output interpretation and bounded hypotheses | Narrow the fault domain and verify a supported resolution |
| L3 engineer | Timeline, contradictory evidence, hybrid topology and cross-service links | Defensible failure analysis and a reviewed change plan |
| L4 specialist | Full provenance, alternative explanations, architecture context and reusable workflow authoring | Review reasoning, resolve complex cases and improve the investigation pack |

L1â€“L4 are organization-specific experience descriptions, not Microsoft roles or security grants. Guided and expert views show the same case and facts. Switching views never changes tenant permissions. Learners can inspect the expert explanation after submitting a decision; assessment mode must not expose its answer before submission.

## Three operating modes

| Mode | Evidence | Persistence and access | Target phase |
|---|---|---|---|
| Practice | Bundled synthetic scenarios | Browser-local progress and export; no account or tenant required | First vertical slice |
| Private workspace | Structured, minimized evidence entered by an authorized operator | Authenticated self-hosted service, case membership, retention and deletion controls | Private pilot |
| Connected investigation | Explicitly selected read-only diagnostic results | Same private service plus approved connector capabilities and audit events | Connector pilot |

The public GitHub Pages site remains a synthetic demo and learning surface. It must not acquire tenant tokens, accept real diagnostic uploads or present itself as a private case-management service. Private uploads require the separate private deployment. No real incident data belongs in public issues, fixtures, screenshots or model evaluation sets.

## First release scope

The first useful increment is one complete Exchange investigation, not broad coverage with shallow answers. It includes intake, structured NDR and trace evidence, a timeline, evidence-backed findings, next checks, a draft change plan, verification, escalation and Markdown/JSON export. A case can end with a useful escalation when evidence is insufficient; it need not claim a root cause.

The next supported workloads are sign-in/Conditional Access and Teams access or membership. Each must satisfy the same acceptance bar before the product claims coverage. The existing OneDrive migration scenario remains available and is not relabeled as a fully supported new-platform workload until migrated and tested.

Live changes, unattended remediation, production PowerShell execution, a general remote shell, multi-organization SaaS, voice interview grading and tenant-wide posture assessment are outside the first release. Tenant assessment becomes a later product area built on reviewed collectors and findings; it is not represented by a new dashboard of placeholder scores.

## Core workspace

1. **Case overview:** scope, impact, owner, workload, topology, operating mode and last update.
2. **Evidence:** structured observations with source, collection time, query scope, quality, parser version and redaction review.
3. **Investigation:** hypotheses with supporting and contradicting observations, missing evidence and recommended checks.
4. **Timeline:** when events happened separately from when evidence was collected or entered.
5. **Plan and verification:** proposed actions, prerequisites, impact, approval reference, rollback and explicit success checks. The tool records approval information; it does not grant organizational approval or execute the plan.
6. **Handoff:** concise incident summary, evidence references, attempted checks, current uncertainty, ownership and next action.

Desktop shows the case navigation, current task and a contextual explanation panel. Mobile stacks these sections and allows intake, evidence review and handoff without a horizontally scrolling desktop table. Guided view expands explanations and prerequisites; expert view keeps evidence, query scope and hypothesis comparisons immediately visible. No page should claim connection or freshness without a successful, timestamped collection.

## Existing product areas

| Area | Evolution | Migration requirement |
|---|---|---|
| Support search | Find reviewed investigations and relevant knowledge passages | Keep current playbooks and source attribution; label keyword search honestly |
| Guided incidents | Persisted cases with evidence and branching reasoning | Retain original cases and regression fixtures while introducing versioned packs |
| Learning | Concepts and short lessons attached to investigation decisions | Preserve module identifiers and browser progress during migration |
| Labs | Interactive synthetic evidence with outcome-based decisions | Grade evidence gathering, interpretation and verification; explain errors |
| Interviews | Scenario answers assessed against a visible rubric | Start with self-assessment and deterministic rubric criteria; add optional model feedback later |
| Scripts | Parameterized read-only collection recipes | Show environment, modules, permissions, constraints and output contract; never execute arbitrary text |
| Catalog | Transparent coverage and prerequisites | Distinguish investigated workflows, authored lessons and planned coverage |

## Intelligence and content quality

The reviewed investigation pack defines required evidence, permitted transitions and output claims. The engine validates those rules before optional AI explanation. A model may explain a finding, suggest a candidate question or summarize reviewed case data. It cannot create an observation, promote a diagnosis to confirmed, change permissions or dispatch a collector.

Every finding is one of: **observed fact**, **supported hypothesis**, **contradicted hypothesis**, **insufficient evidence** or **verification result**. User assertions remain attributed to the user. A collected log entry proves what was recorded within its scope; it does not automatically prove a universal root cause. Use descriptive support strength and missing-evidence explanations, not invented percentage confidence.

Knowledge entries retain an official source URL, applicable workload/environment, reviewed date, author and pack version. Source freshness is visible. A stale entry creates a review task and a visible caution; it is not silently presented as current. Source changes must run affected regression cases before pack promotion.

## Success measures and release gates

For the first Exchange pack, all acceptance fixtures in the companion specification must pass. No fixture may produce a confirmed root cause from the NDR code alone, an empty trace, a failed collector or an unrelated service advisory.

During the private pilot, use synthetic exercises to establish baseline and completion time, then compare the same exercises with the tool. Proposed usability gate: at least four of five representative operators can produce a complete, accurate handoff without facilitator intervention, including one learner and one L1 operator. This is a release target, not an existing measurement.

The review checklist must cover keyboard completion, screen-reader labels, phone layout, authorization, evidence handling, export correctness, recovery and deletion. All tenant calls in the connector pilot must map to an approved capability, actor, scope and audit event. Unsupported or failed diagnostics must remain visibly incomplete.

## Delivery and governance

Implementation is split into small PRs with measurable exit criteria in the backlog. The first vertical slice uses synthetic fixtures, browser-local cases and deterministic analysis. The private backend follows after its authentication and data-handling gates are met. Live read-only connectors and optional AI are independent later phases.

Under [project governance](../../GOVERNANCE.md), material architecture changes receive at least seven days of public RFC feedback. Keep this proposal open for that period; record the decision and resolved objections before merging the architecture choice. The user has authorized preparation of the proposal, not a production deployment, tenant consent or a change to published main.

Decisions proposed here: evidence-first case engine; offline synthetic practice; self-hosted single-organization private pilot; manual evidence before live connectors; optional AI; separate deployment from the public demo. Hosting provider, operating budget and first pilot organization remain open until a deployment is planned.

Companion documents: [architecture](../design/INVESTIGATION_ARCHITECTURE.md), [first Exchange workflow and acceptance criteria](../specs/EXCHANGE_INVESTIGATION_V1.md), [phased backlog](../planning/INVESTIGATION_BACKLOG.md).
