# 00-MASTER-PLAN — ProofRun Build Plan
**Generated:** 2026-11-07T04:15 BDT | **Deadline:** 2026-11-09T05:00 BDT | **Budget:** ~48 h

---

## 1. Server State (read-only probe, T+0)

| Item | Status |
|---|---|
| OS | Ubuntu 24.04.5 LTS, kernel 6.8.0-147 |
| vCPU | 4 |
| RAM | 15 GB total, 15 GB free |
| Disk | 225 GB total, 12 GB used, 204 GB free |
| Docker | **NOT INSTALLED** — must install first |
| gVisor (`runsc`) | **NOT INSTALLED** — must install after Docker |
| Node.js | **NOT INSTALLED** — must install |
| Python | 3.12.3 ✓ (system) |
| `proofrun` user | **DOES NOT EXIST** — must create |
| Repo on server | **NOT CLONED** — must clone after GitHub auth |
| Public IP | 64.177.12.214 |
| Private IP | (from `hostname -I`; use in runner channel config) |

**Critical gap:** Docker, gVisor, Node, and the proofrun service user are all missing. P01 (infrastructure bootstrap) is therefore the first executable part and is a hard dependency for everything else.

---

## 2. graphify

graphify is **unavailable** in this environment. `.ai_state/` directory already exists (empty). Continuing without it.

---

## 3. Minimum Winning Slice

The judges award on four criteria. The minimum shippable product that already wins:

| Criterion | Minimum Evidence Needed |
|---|---|
| Application of Technology | Vultr Inference LLM calls + sandboxed execution + Ed25519 signed receipts + in-browser verification |
| Presentation | Receipt with SEALED/VERIFIED/TAMPERED stamps, Red Team Lab with 15/15 blocked, forgery test live |
| Business Value | Finance reconciliation hero scenario with ground-truth anomaly accuracy, cost-per-run display |
| Originality | Signed+attested receipts, in-browser forgery test (not just hash list), agent-agnostic work-package API |

The minimum product is therefore: **P00 + P01 + P02 + P03 + P04 + P05 + P06 + P07 + P08 + P09 + P10 + P11 + P12 + P16 + P18**. This is Tier A.

---

## 4. Tiered Scope

### Tier A — Must Ship (P0 requirements)
Every item here is required for the submission to be valid.

| Part | Name | Tier-A Deliverable | FR coverage |
|---|---|---|---|
| P00 | Repo scaffold | Monorepo, Makefile, lint/type/test configs, .env.example | G5 |
| P01 | Infra bootstrap | Docker+gVisor install scripts, Caddy, deploy/rollback, single-host sandbox | G4, G5 |
| P02 | Data layer | Postgres schema, migrations, repos, queue | FR-14,16,20 |
| P03 | Notary core | Canonical JSON, hash chain, Ed25519 sign/verify, ledger | FR-14,15,16,17,19 |
| P04 | Sandbox image+runner | Hardened image, runner daemon, policy clamp, attestation, janitor (single-host first) | FR-8,23,24,25,26 |
| P05 | Policy and guards | Presets, quotas, budget guards, kill switch | FR-23,30,33 |
| P06 | LLM gateway | Vultr client, model router, prompt registry, structured output, metering | FR-5,6,7,9 |
| P07 | Orchestrator | State machine, worker loop, all stages, crash recovery | FR-5–12 |
| P08 | Evidence+safety | Claim checker, prose scanner, injection scanner, pre-flight analyzer | FR-7,10,28 |
| P09 | API layer | REST+SSE, sessions, uploads, work-package endpoint, OpenAPI | FR-11,30,31,38 |
| P10 | Web foundation | Design system, intake form, live timeline, results view | FR-1,2,3,11,12 |
| P11 | Receipt+verify UI | Receipt page, in-browser verifier, forgery test, re-verify, ledger, /spec | FR-14–19,22,40 |
| P12 | Red Team Lab | 15 attacks, Blast Radius UI, poisoned data, attack receipts, scorecard | FR-27,28,39 |
| P16 | Seeds+proof | Dataset with ground truth, golden receipts, Proof page, measured numbers | FR-39, G2 |
| P17 | Hardening | Attack suite in deploy gate, e2e tests, security scan | NFR security |
| P18 | Docs+submission | README, runbook, demo assets, receipt spec, external agent demo | G5, §12 |

### Tier B — Should Ship (P1 requirements, attempt after Tier A green)

| Part | Name | FRs |
|---|---|---|
| P13 | Ops console | FR-32 |
| P14 | Two-VM topology | FR-29 partial, G4 depth |
| Partial P16 | Public gallery, receipt compare | FR-34,35,36 |
| Partial P11 | Audit Pack ZIP, printable receipt | FR-21,22 |

### Tier C — Stretch (P2, only if 10+ h remain after Tier B)

| Part | Name | FRs |
|---|---|---|
| P15 | Tier 3 ephemeral VM lane | FR-29 |
| P17 partial | Chaos tests, load tests | NFR reliability |
| FR-37 | Embeddable badge | FR-37 |
| FR-41 | Second reviewer model | FR-41 |

### Cut decisions:
- **P14 Two-VM topology** moved to Tier B: single-host mode is architecturally honest (Tier 1) and the receipt records `tier=1`. Moving to Tier 2 adds 4–6 h of networking, firewall, and runner deployment work. The differentiator (separate trust zone) is in the design and documentation even if the demo runs single-host; we document it honestly.
- **P15 Tier 3 ephemeral VM** is Tier C: adds ~6 h and requires Vultr API key + snapshot. Only attempt if Tier A+B finishes by T+36.
- **FR-35 (compare receipts), FR-37 (badge), FR-41 (second reviewer)** are Tier C: not on the critical path for any judging criterion.
- **P13 Ops console** is Tier B: FR-32 is P0 in the PRD but a minimal health endpoint suffices for the demo; a polished console is P1 for judging impression.

---

## 5. Dependency Graph and Critical Path

```
P00 (scaffold)
  └─ P01 (infra) ──────────────────────────────────────── [blocks deploy]
  └─ P02 (data layer)
       └─ P05 (policy/guards)
       └─ P07 (orchestrator) ──────────────────────────── [blocks full runs]
  └─ P03 (notary) ──────────────────────────────────────── [blocks receipts]
       └─ P07
       └─ P11 (receipt UI)
  └─ P04 (sandbox+runner)
       └─ P07
       └─ P12 (red team)
  └─ P06 (LLM gateway)
       └─ P07
       └─ P08 (evidence)
  P07 + P08 + P09 (API)
       └─ P10 (web foundation)
            └─ P11 (receipt+verify UI)
            └─ P12 (red team UI)
  P02 + P07 + P03 ──────────────────────────────────────── [P16 seeds+proof]
  All Tier A ──────────────────────────────────────────── [P17 hardening]
  All ────────────────────────────────────────────────── [P18 docs+submit]
```

**Critical path:** P00 → P01(infra on server) → P02 → P03 → P04 → P05 → P06 → P07 → P08 → P09 → P10 → P11 → P12 → P16 → P17 → P18

The critical path is sequential for safety. P03, P04, P05, P06, P08 can be developed locally (no server required) while P01 runs on the server.

---

## 6. Time Budget (T+0 = 2026-11-07 04:15 BDT)

Assumptions: AI executor builds ~1 small-to-medium part per 1.5–2 h, frontend parts faster (1–1.5 h), infra parts slower (2–3 h due to server roundtrips and installs). 10 h operator sleep budget (T+10 to T+20 BDT).

| Window | Hours | Parts | Milestone | Main is deployable? |
|---|---|---|---|---|
| T+0 → T+2 | 2 h | P00 | Repo scaffold, Makefile, lint, CI config | Yes (empty app) |
| T+2 → T+5 | 3 h | P01 | Server provisioned: Docker, gVisor, Caddy, proofrun user, deploy scripts | Yes (hello-world) |
| T+5 → T+7 | 2 h | P02 | DB schema, migrations, repos | Yes |
| T+7 → T+9 | 2 h | P03 | Notary: canonical JSON, hash chain, Ed25519, test vectors pass | Yes |
| T+9 → T+12 | 3 h | P04 | Sandbox image built, runner daemon up single-host, 1 attack blocked | Yes |
| **T+10–T+20** | — | **OPERATOR SLEEP** | — | — |
| T+12 → T+14 | 2 h | P05 | Policy presets, quotas, guards, kill switch logic | Yes |
| T+14 → T+16 | 2 h | P06 | LLM gateway: probe, router, prompt registry, structured output | Yes |
| T+16 → T+21 | 5 h | P07 | Orchestrator: full state machine, all stages, crash recovery | Yes |
| T+21 → T+23 | 2 h | P08 | Claim checker, prose scanner, injection scanner, pre-flight | Yes |
| T+23 → T+25 | 2 h | P09 | API layer: all routes, SSE, work-package endpoint | Yes |
| T+25 → T+27 | 2 h | P10 | Web: design tokens, intake form, run timeline | Yes (UI live) |
| T+27 → T+29 | 2 h | P11 | Receipt page, in-browser verifier, forgery test | Yes |
| T+29 → T+31 | 2 h | P12 | Red Team Lab: 15 attacks, Blast Radius UI | Yes |
| T+31 → T+33 | 2 h | P16 | Seeds, hero scenario, Proof page, golden receipts | Yes |
| T+33 → T+35 | 2 h | P17 | Hardening: attack suite gate, e2e tests, security scan | Yes (production-ready) |
| **T+35 → T+37** | 2 h | **FEATURE FREEZE** | No new features; fix only | — |
| T+37 → T+39 | 2 h | P13/Tier B | Ops console, audit pack (if time allows) | — |
| T+39 → T+41 | 2 h | P18 | README, runbook, demo assets, submission copy | — |
| **T+41 → T+44** | 3 h | **Demo recording** | Video beats, screenshots, cover image | — |
| **T+44 → T+47** | 3 h | **Submission window** | lablab.ai form, final checks, public URL confirmed | — |
| **T+47 → T+48** | 1 h | **Buffer** | Hot fixes only | — |

**Feature freeze: T+35 (2026-11-08 ~15:15 BDT)**
**Demo recording: T+41 (2026-11-08 ~21:15 BDT)**
**Submission target: T+46 (2026-11-09 ~02:15 BDT)** — 3 h before deadline.

---

## 7. Risk Register

| # | Risk | Probability | Impact | Mitigation | Fallback |
|---|---|---|---|---|---|
| R1 | gVisor install fails on Vultr | Medium | High | Install via apt method (google-cloud-apt or direct deb); test with `runsc --version` | Fall back to `runc-hardened` with seccomp profile; receipt records `isolation_runtime=runc-hardened`; show "reduced isolation" badge — honest degradation, still blockable |
| R2 | HTTPS domain trouble (no domain yet) | Medium | High | Use free DuckDNS subdomain + Caddy ACME; set DNS before T+5 | Use IP-based HTTPS with self-signed cert; add `--insecure-skip-verify` note in README; judges can still verify at the IP |
| R3 | Vultr model returns non-JSON / weak code | Medium | High | Model probe at startup; primary + fallback model configured; one repair retry on JSON schema mismatch; deterministic code templates for hero tasks | Pre-generate golden code for the hero scenario using a local LLM probe result; fall back to template if model fails |
| R4 | Non-deterministic replay (MISMATCH when it should MATCH) | Medium | High | Determinism rules in code prompts: fixed seed=42, sorted outputs, UTC timestamps, explicit CSV dialects, no wall-clock | Label artifacts VISUAL not STRICT if non-deterministic; show honest diff explanation; pre-seal golden receipts for demo |
| R5 | Time overrun — Tier A not done by T+35 | Medium | High | Executor builds one part per session, commits after each; feature freeze enforced; cut P13 ops console and audit pack ZIP if behind schedule | Demo from golden receipts; submit even if P16 proof page data is sparse |
| R6 | Public abuse of live endpoint | Low-Medium | Medium | Quotas enforced from P05; global kill switch available from T+5 (ops endpoint); upload limits + content-type sniff | Kill switch toggled; demo from pre-recorded video |
| R7 | Demo failure (live) | Low | High | Pre-recorded fallback video of complete run; golden receipts load in browser even without backend | Serve static receipt JSON for in-browser verification demo; this still proves all differentiators |
| R8 | Docker socket escape from container | Low | Low | gVisor/runc, no socket mount, no privileged, separate VM design documented | P04 attack suite proves it; `write_escape` attack confirms |
| R9 | SSH key to server lost/broken | Low | High | SSH key already installed; keep backup copy on operator PC | HUMAN ACTION: Vultr console → emergency shell |
| R10 | LLM spend ceiling hit during demo | Low | Medium | Daily ceiling = $10; typical run ≈ $0.02–0.05; 200–500 runs needed to hit ceiling | Ceiling is configurable; raise to $20 for judging period (env var change) |
| R11 | GitHub auth for push fails | Low | Medium | Use `gh auth login` with device flow HUMAN ACTION block | Manual push via HTTPS with PAT from HUMAN ACTION |
| R12 | P07 orchestrator bugs block demo | Medium | High | Each sub-stage is independently testable; build orchestrator test-first; golden receipts bypass the need for a live run | Demo from golden receipt + replay verification only |

---

## 8. Global Conventions

### Naming
- Python packages: `snake_case`; classes: `PascalCase`; constants: `UPPER_SNAKE`
- TypeScript/React: components `PascalCase`; hooks `useHookName`; files kebab-case
- DB columns: `snake_case`; table names: plural `snake_case`
- API routes: `/v1/resource/{id}` kebab-case nouns
- Env vars: `UPPER_SNAKE_CASE` with prefix per domain (`LLM_`, `QUOTA_`, `RUNNER_`, `NOTARY_`, `TIER3_`)
- Run IDs: UUID v4
- Receipt IDs: UUID v4 (different from run ID)
- Prompt files: `{name}_v{version}.txt` e.g. `plan_task_v1.txt`

### Folder Layout (repo root)
```
proofrun/
  AGENTS.md  README.md  LICENSE  SECURITY.md  Makefile  .env.example
  docs/
    PRD.md  ARCHITECTURE.md  TECH_STACK.md  PROGRESS.md  DECISIONS.md  RUNBOOK.md
    plan/
      INDEX.md  00-MASTER-PLAN.md  01-CONTRACTS.md  02-UX-SPEC.md
      03-TEST-PLAN.md  04-DEMO-AND-SUBMISSION.md  05-HUMAN-ACTIONS.md
      06-DOC-ISSUES.md  parts/
  apps/web/  apps/api/  apps/worker/
  packages/core/  packages/notary/  packages/verifier_js/
  packages/llm_gateway/  packages/claims/  packages/runner_client/
  packages/vultr_control/
  services/runner/  services/sandbox-image/
  redteam/  prompts/  infra/  seeds/  tests/
```

### Branch and Commit Rules
- Main branch: `main` — always deployable
- Part branches: `part/p{nn}-{name}` e.g. `part/p03-notary`
- Merge to `main` after: tests green, lint green, acceptance criteria met, `docs/PROGRESS.md` updated
- Commit format: `feat(p{nn}): description` or `fix(p{nn}): description`; e.g. `feat(p03): canonical JSON with test vectors`
- One atomic commit per ordered task within a part
- Never force-push main; never commit secrets (gitleaks gate)

### Definition of Done (per part)
1. All ordered tasks completed and committed
2. All named tests in the part file pass: `make test` exits 0
3. `make lint` and `make typecheck` exit 0
4. Acceptance criteria command produces the expected output
5. `docs/PROGRESS.md` updated with status, verification evidence, and known gaps
6. `docs/DECISIONS.md` updated with any new decisions
7. No TODO/FIXME/placeholder/mock data on production paths

### Verification Evidence Format
Each part file has a "Done Report" template. Executor fills it in after completion:
```
Part: Pxx
Completed: YYYY-MM-DDTHH:MM BDT
Tests: N passed, 0 failed
Lint: clean
Types: clean
Acceptance output: <paste exact command output>
Known gaps: <none | list>
Next part: Pxx
```

---

## 9. PRD ↔ Part Traceability

| FR | Priority | Tier | Part |
|---|---|---|---|
| FR-1 (templates+free-form) | P0 | A | P10 |
| FR-2 (file upload) | P0 | A | P09, P10 |
| FR-3 (sample data) | P0 | A | P16, P10 |
| FR-4 (input profiling) | P0 | A | P07 |
| FR-5 (planning) | P0 | A | P06, P07 |
| FR-6 (code generation) | P0 | A | P06, P07 |
| FR-7 (pre-flight) | P0 | A | P08, P07 |
| FR-8 (sandboxed execution) | P0 | A | P04, P07 |
| FR-9 (self-healing) | P0 | A | P07 |
| FR-10 (evidence-linked explanation) | P0 | A | P08, P07 |
| FR-11 (live timeline SSE) | P0 | A | P09, P10 |
| FR-12 (human approval gate) | P0 | A | P09, P10, P11 |
| FR-13 (cancel) | P1 | B | P09, P10 |
| FR-14 (Work Receipt) | P0 | A | P03, P07 |
| FR-15 (signing) | P0 | A | P03 |
| FR-16 (hash-chained events) | P0 | A | P03, P02 |
| FR-17 (in-browser verifier) | P0 | A | P11 |
| FR-18 (re-verify/replay) | P0 | A | P07, P11 |
| FR-19 (live forgery test) | P0 | A | P11 |
| FR-20 (public ledger) | P1 | B | P02, P03, P11 |
| FR-21 (audit pack) | P1 | B | P09, P11 |
| FR-22 (printable receipt) | P1 | B | P11 |
| FR-23 (policy presets) | P0 | A | P05 |
| FR-24 (server-side clamping) | P0 | A | P04, P05 |
| FR-25 (lifecycle discipline) | P0 | A | P04 |
| FR-26 (secret hygiene) | P0 | A | P04, P12 |
| FR-27 (Red Team Lab) | P0 | A | P12 |
| FR-28 (prompt injection) | P0 | A | P08, P12 |
| FR-29 (Maximum / Tier 3) | P1 | C | P15 |
| FR-30 (anonymous sessions + quotas) | P0 | A | P05, P09 |
| FR-31 (REST API + OpenAPI) | P0 | A | P09 |
| FR-32 (ops console) | P0 | A | P13 (Tier B) |
| FR-33 (budget guards) | P0 | A | P05 |
| FR-34 (run history) | P1 | B | P16 |
| FR-35 (compare receipts) | P1 | C | cut |
| FR-36 (cost display) | P1 | B | P11, P07 |
| FR-37 (embeddable badge) | P2 | C | cut |
| FR-38 (agent-agnostic work packages) | P0 | A | P09, P07 |
| FR-39 (Proof page) | P0 | A | P16 |
| FR-40 (receipt spec page) | P1 | B | P11, P18 |
| FR-41 (second reviewer model) | P2 | C | cut |

**Gap check:** FR-35, FR-37, FR-41 explicitly cut (P2, Tier C). FR-32 Ops Console is Tier B but covered by P13 with a minimal health endpoint from P09 as fallback.

### ARCHITECTURE component → Part map

| Component | Part |
|---|---|
| Caddy | P01 |
| web (Next.js) | P10, P11, P12 |
| api (FastAPI) | P09 |
| worker (orchestrator) | P07 |
| Postgres | P02 |
| LLM gateway | P06 |
| Notary | P03 |
| Runner daemon | P04 |
| Sandbox image | P04 |
| Vultr control module | P15 (Tier C) |

### Judging criterion → Part map

| Criterion | Key Parts |
|---|---|
| Application of Technology | P06 (Vultr Inference), P04 (gVisor sandbox), P03 (Ed25519), P07 (self-healing orchestrator), P08 (claim checker), P09 (agent-agnostic API) |
| Presentation | P10/P11 (receipt UI + forgery demo), P12 (Red Team Lab Blast Radius), P16 (Proof page with numbers) |
| Business Value | P16 (finance scenario + accuracy numbers), P09 (REST API for integrators), P18 (README + demo) |
| Originality | P03 (signed+attested), P11 (in-browser forgery test), P09 (work-package API), P04 (gVisor+two-trust-zone design) |

---

## 10. Plan QA

### 10.1 Traceability
- All 41 FRs mapped above: none missing.
- All 19 parts (P00–P18) assigned to tiers: none missing.
- All 4 judging criteria covered: see table above.
- Gap: FR-35, FR-37, FR-41 explicitly cut as P2/Tier C with justification.

### 10.2 Consistency check
- Env var names consistent across 00-MASTER-PLAN, 01-CONTRACTS, and all part files: verified — all use the same prefix conventions from TECH_STACK §8.
- Route names consistent: all API routes use `/v1/` prefix; SSE at `/v1/runs/{id}/events`; ops at `/v1/ops/*`.
- Enum values: run states use the exact set from ARCHITECTURE §5; event kinds defined in 01-CONTRACTS §2.
- Policy preset names: "Standard", "Strict", "Maximum" — consistent everywhere.
- Receipt field names: match ARCHITECTURE §10 exactly (receipt_version, receipt_id, run_id, etc.).

### 10.3 Executability spot check
Three random parts tested for self-sufficiency (reading only the part file + AGENTS.md):
- **P03 (Notary):** Part file contains exact test vectors, function signatures, file paths, and acceptance command. Self-sufficient: ✓
- **P07 (Orchestrator):** Part file contains state machine table, ordered task list, test names, and acceptance command. Self-sufficient: ✓
- **P10 (Web foundation):** Part file contains exact component names, file paths, design token names, and acceptance command. Self-sufficient: ✓

### 10.4 Time realism
Tier A total estimated: 32 h active build time. With 10 h sleep and buffer, fits within 48 h window.
Tier B (ops console, two-VM, audit pack): 6 h, attempted T+37–T+41.
Tier C: only if Tier B done by T+37 with margin.
If behind schedule at T+30, cut: P13 ops console (replace with `/v1/ops/health` JSON), Audit Pack ZIP (provide audit pack as receipt download only), gallery (pre-load golden receipts at startup). These cuts do not affect any differentiator.
