# M365 GPT — Community Edition

> **Open-source guided incident investigation, Microsoft 365 learning, simulated labs and interview practice.**
> Independent community software. **Not affiliated with, endorsed by, or sponsored by Microsoft.**

**Status:** `v0.2.0-alpha` / educational proof of concept. This is **not a generative AI service** or a tenant-connected diagnostic tool. The core works offline in a browser and requires **no subscription, account, API key, or Microsoft 365 tenant**.

## Why it exists

Official documentation tells you how a product works. This community project aims to teach **how to investigate**, combining guided evidence-based decisions, source links, best practices, simulated labs, interview practice and reusable incident notes. It should never claim to diagnose a live tenant without authorized observations.

## What you can use now

| Feature | Present in alpha | Limits |
|---|---|---|
| Guided incident decision trees | **3 reviewed starter scenarios** | Hypothetical outcomes, not a live diagnosis |
| Learning academy | 16 starter modules | Not complete coverage for every service |
| Service catalog | 22 categories | Many are future topics |
| Support library | 10 authored playbooks | Keyword matching, not model reasoning |
| Simulated course labs | 16 decision checks | Browser-only and educational |
| Script reference library | 12 read-only snippets | Review suitability before using |
| Interviews | Questions across selected levels | Not automated spoken assessments |
| Incident export | Markdown file, in-browser | Notes not synced; sanitize before use |
| Optional AI | Local development sample only | Requires user-supplied API key and may incur cost |
| Graph/tenant connection | **Not implemented** | No tenant permissions or production access |

### Three first guided incidents

1. **Exchange & Hybrid** — 554 5.7.1 external relay rejection; identify where in the path the rejection originated.
2. **Entra ID & Security** — Conditional Access sign-in block; review actual event/policy evaluation before proposing changes.
3. **Microsoft 365 Migrations** — OneDrive files not visible after migration; investigate job reports, scope, link/location and timing.

The investigation engine never executes diagnostic commands. Each branch gives a read-only evidence check, interpretation and a follow-up choice. Reaching an outcome is not proof of a real root cause.

## Try it in less than a minute

**Option A — easiest:** Download the project and open `index.html` in a modern desktop or mobile browser. Select **Guided Incidents** to investigate a scenario. (Some privacy-restricted browsers may limit local file features.)

**Option B — serve it locally (recommended):**

```bash
cd m365-gpt-community
python -m http.server 8000 --bind 127.0.0.1
```

Visit **http://127.0.0.1:8000/** or directly **http://127.0.0.1:8000/guided/**. This uses Python's built-in local server and no API key. Stop with `Ctrl+C`. Do not expose this dev server on the internet.

### Run repository validation

Requires Python 3.10+ (and Node.js for optional syntax checks).

```bash
python scripts/build_cases.py --check
python -m unittest discover -s tests -v
python scripts/check_repo_safety.py
node --check guided/engine.js
```

To rebuild generated incident data after contributing a new case:

```bash
python scripts/build_cases.py
```

## Repository map

### Scenario library and executable packs

The proposed scenario-library interface unifies all existing playbooks and
learning modules across the 22 catalog areas. It distinguishes authored material,
planned coverage, command references and executable packs. A catalog listing is
not a claim of complete production automation.

The first [executable mail-flow pack](automation/mail-flow/README.md) adds a
standalone PowerShell collector, fixture/live modes, tenant checks, unattended
authentication paths, bounded retries and JSON/CSV/HTML/log/handoff output. It
has offline and mocked-adapter tests; live-tenant verification is pending. Other
scenarios retain their existing material and are not labeled as runnable packs.

To rebuild its downloadable archive and run validation:

```bash
python scripts/build_automation_pack.py
python -m unittest discover -s tests -v
node tests/test_library.mjs
```

PowerShell 7.2+ is required for executable-pack tests and is required by CI.
The browser does not execute PowerShell or connect to tenants. No deployment or
tenant permission changes are made by opening the library.

```text
m365-gpt-community/
├── index.html, app.js, styles.css, data.js     # Static academy / curated support finder
├── content.json                                # Authored modules, playbooks and examples
├── guided/
│   ├── index.html, workflow.css, engine.js     # Guided investigation interface
│   └── cases.js                               # GENERATED from incidents/*.json
├── incidents/                                 # Reviewable source scenarios (JSON)
│   ├── exchange-hybrid-relay-denied.json
│   ├── entra-conditional-access-block.json
│   └── migration-onedrive-missing-files.json
├── scripts/                                   # Build, DCO and content-safety validation
├── tests/                                     # Offline unit tests
├── docs/                                      # Architecture, roadmap, policies and guidance
├── .github/                                   # CI, templates and community workflows
├── LICENSE / NOTICE                           # Apache License 2.0 / attribution
├── CONTRIBUTING.md / CODE_OF_CONDUCT.md
├── GOVERNANCE.md / SECURITY.md
└── local_ai_server.py                         # OPTIONAL localhost-only, billed API sample
```

## Community and contribution rules

Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a case. Contributors retain copyright and offer their original contributions under [Apache License 2.0](LICENSE). Commits must include a DCO sign-off (`git commit -s`). Proposals and major decisions are public by default under [GOVERNANCE.md](GOVERNANCE.md); security reports go through the private process described in [SECURITY.md](SECURITY.md).

- [Content quality and peer-review standard](docs/CONTENT_STANDARD.md)
- [Architecture and privacy boundary](docs/ARCHITECTURE.md)
- [Planned milestones and acceptance criteria](docs/ROADMAP.md)
- [Agent guardrails for a future AI layer](docs/AGENT_POLICY.md)
- [How to publish the repository and static demo](docs/PUBLISHING.md)

**Never post** real customer NDRs, mail content, user records, access tokens, directory IDs, tenant-specific endpoints, client secrets, PowerShell credentials or sensitive traces in public issues, pull requests or labs. Reproduce with invented data or redact locally before opening a public issue.

## Costs and deployment

- The static website is free to self-host or publish with GitHub Pages. A GitHub Pages site is not itself a private tenant backend.
- Visitors do not need ChatGPT, OpenAI, or Microsoft 365 subscriptions to use the public content.
- AI inference **is not free by definition**; an optional local sample accepts a user-provided API key and can result in charges. **Do not publish** `local_ai_server.py` as-is; it lacks public-user authentication, tenant isolation and per-user rate limits.
- No tracking, analytics, sign-in, cookies, or server-side incident-note storage is present in the static default release. Academy progress is saved in the user's browser using `localStorage`; guided notes remain in page memory until export.

## License, trademarks and attribution

Copyright 2026 M365 GPT contributors. Original first-party materials are under Apache-2.0 unless otherwise noted. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Product names and trademarks belong to their respective owners. External Microsoft documentation is **linked**, not copied; community-contributed content must be original or carry compatible rights. The working project name should be reviewed for public trademark/branding suitability prior to launch.
