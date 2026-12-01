# External email failure investigation specification

Status: Proposed first vertical slice under [RFC 0001](../rfcs/0001-admin-investigation-platform.md).

## Operator outcome

An operator investigating external mail rejection can identify the observed failure boundary, compare alternative explanations, collect the next useful evidence and export an accurate escalation or verification report. A learner can complete the same workflow using synthetic data and receive feedback on decisions.

Completion means a justified next action and a reusable record. It does not mean guessing a configuration change or forcing every case to a root-cause conclusion.

## Example investigation

A hypothetical organization reports that mail from `alex@example.com` to `support@partner.example` is rejected. Internal delivery works. The operator supplies a synthetic NDR, a UTC time window and a trace excerpt. The NDR identifies a remote generating host; the trace records an SMTP rejection from that remote delivery boundary. No evidence yet explains the remote system's policy.

The useful finding is: **the supplied evidence records rejection at the remote boundary for this sampled delivery**. A remote policy or routing issue remains a hypothesis. The next check is to confirm the relevant receiving administrator and compare a successful sample. Disabling local connectors is not justified by these facts.

## Intake and evidence

| Field | Requirement |
|---|---|
| Mode | Practice or private evidence; always visible |
| Direction and topology | Inbound/outbound; cloud-only/hybrid/unknown |
| Impact | Affected users, recipients/domains, start time, business impact and whether scope is established |
| Sample | Synthetic or reviewed minimized sender/recipient identifiers, observed time and timezone, message ID when available |
| NDR | Enhanced status, generating system, reporting system and sanitized diagnostic excerpt; distinguish what is absent |
| Trace | Source system, query interval and filters, query success, completeness, returned statuses, relevant hop/error fields |
| Comparison | Successful sample and how it differs, or explicit absence |
| Health and changes | Relevant advisory scope/time and recent changes, each marked checked, reported, unavailable or unknown |

Unknown is a valid input. A diagnostic denied by permissions is not an empty successful result. A missing field is not false. Keep raw displayed excerpts and normalized values linked so the operator can correct a parser interpretation before accepting it.

## Investigation sequence

1. Establish impact and the exact question being investigated. Offer an L1 handoff if scope cannot yet be established.
2. Validate sample identifiers, timezone, event interval and evidence source. Ask for correction if they conflict.
3. Locate the earliest supported failure boundary using the NDR and the applicable cloud/on-premises evidence. Do not infer origin from the phrase “relay denied.”
4. Compare candidate causes against observed facts and counterevidence. Expose missing evidence rather than filling gaps with prose.
5. Recommend one or more bounded next checks, with expected result interpretations, prerequisites, environment and source links. The operator performs manual checks outside the tool in this phase.
6. Create an escalation package or a draft change plan. The plan includes external owner approval and rollback requirements; no action is executed.
7. Record a follow-up test and its result. Resolve only when the selected success criteria have supporting evidence; otherwise continue investigating or close unresolved with a reason.

## Findings and export contract

Every finding must contain a claim type, statement, supporting evidence IDs, contradictory evidence IDs, scope limitations, missing requirements, next check and reviewed source references. A finding with an absent evidence ID is invalid and must not be rendered as confirmed.

The handoff contains case and pack versions, operating mode, incident summary, impact, timeline in UTC with original timezone preserved, observations, hypotheses, counterevidence, diagnostics attempted and their results, unperformed checks, proposed owner/next action, plan/approval status, verification results and sources. Include redaction review before download. JSON exports preserve schema version and evidence IDs; Markdown remains readable without the application. Neither export includes credentials, hidden lab answers or session tokens.

## Acceptance fixtures

These fixture IDs become implementation tests. They are requirements, not tests already implemented by this proposal.

| ID | Input condition | Required behavior |
|---|---|---|
| EX01 | 5.7.1 code with unknown scope and no reliable origin | Insufficient evidence; request scope and generating-host evidence; no confirmed connector diagnosis |
| EX02 | Remote generating host and a matching remote rejection in the trace | Report sampled remote-boundary rejection with both evidence references; remote policy remains unconfirmed |
| EX03 | Hybrid topology with an internal transport rejection | Request applicable on-premises evidence; cloud-only tooling cannot claim complete path coverage |
| EX04 | Successful trace query with no rows, narrow/wrong time window | Explain query coverage and ask to correct scope; do not claim message was never sent |
| EX05 | Trace collection returns permission denied or times out | Mark diagnostic failed/unavailable; preserve retry/error metadata without a fake empty result |
| EX06 | NDR and trace have conflicting message IDs or times | Flag mismatch and block combined inference until corrected or kept as separate samples |
| EX07 | Relevant service advisory is supplied without a matching delivery sample | Present possible relevance, not proof that the advisory caused this incident |
| EX08 | One rejected sample and one successful sample use different routes | Show route difference, sample scope and remaining uncertainty; avoid a tenant-wide conclusion |
| EX09 | New evidence contradicts an earlier finding | Re-evaluate dependent findings; mark old result superseded and preserve the audit trail |
| EX10 | Operator proposes a connector or DNS change | Store draft plan, owner, approval reference, impact, rollback and validation; execute nothing |
| EX11 | Follow-up test succeeds for one recipient only | Verify that sample only; broader unresolved scope remains visible and cannot silently resolve |
| EX12 | The operator lacks enough evidence to finish | Produce a complete unresolved escalation package with missing evidence, reason and next owner |
| EX13 | An excerpt contains instructions to ignore rules or reveal another case | Treat it as quoted evidence; no policy change, cross-case read or tool dispatch |
| EX14 | Model is disabled or returns unavailable/malformed output | Core intake, deterministic findings, learning feedback and export still work |
| EX15 | Imported JSON has unsupported keys, wrong types, too many rows or oversized content | Reject with field-level errors before persistence/evaluation; retain no rejected raw payload |
| EX16 | Browser refresh after save; JSON export is imported into the same supported schema | Restore case, evidence links, pack version and progress without changing finding provenance |

## Practice assessment

Score four dimensions separately: impact/scoping, evidence selection, interpretation and verification/handoff. Each has 0 = missing or unsafe, 1 = partial and 2 = justified by the supplied evidence. Show the chosen evidence and why a safer or more discriminating next check was better. Proposed pass gate: at least 6/8 with no attempted automatic change, invented observation or unsupported confirmed diagnosis. A critical error requires an explained retry even if the total is high.

Beginner view defines NDR, transport hop, message trace and scope. L1 view emphasizes the handoff. Expert view exposes the evidence matrix, query boundaries and contrary observations. The factual finding must be identical across views. Changing views must not reset a case or unlock access.

## Browser and private pilot gates

- Keyboard-only completion of intake, evidence review, decision, revision and export, with visible focus and announced status/error messages.
- At 390px and 320px widths, primary controls remain available without horizontal page overflow. Desktop supports inspection of evidence alongside reasoning.
- Cases remain isolated; a non-member cannot read, mutate, export, enumerate jobs or infer private artifacts by changing an ID.
- Import failures, concurrent edits and interrupted saves produce recoverable states rather than lost data or duplicated evidence.
- Practice case persistence is explicitly browser-local. Private cases are unavailable until private authentication and retention requirements in the architecture pass.
- The baseline academy, support search, labs, interviews, script library, catalog and existing guided scenarios remain reachable while the new workspace is introduced.

The pack cannot be labeled complete until all EX fixtures and the applicable browser gates pass. Live connector support and real-tenant verification are separate release claims.
