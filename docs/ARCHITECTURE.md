# ARCHITECTURE — ProofRun

Authoritative technical design. If this conflicts with PRD.md, this file wins (except AGENTS.md outranks both).

---

## 1. Design principles

1. **Separate trust zones.** The thing that decides and signs (control plane) is never the thing that executes untrusted code (sandbox host).
2. **The model proposes; deterministic code disposes.** LLM output is untrusted input to validators, policy, the sandbox, and the claim checker.
3. **Containment is enforced below the application.** Kernel/runtime isolation, not "please don't" prompts.
4. **Everything important is recorded, chained, and signed.**
5. **Fail closed, degrade loudly.** Weaker isolation is allowed only if it is recorded in the receipt.
6. **Boring infrastructure.** One Compose stack per host, Postgres, one reverse proxy. No Kubernetes, no message broker.
7. **Interfaces over implementations.** LLM, runner, artifact store, and Vultr API are all behind typed interfaces so each is testable and replaceable.

## 2. Topology

```mermaid
flowchart LR
  U[Browser] -->|HTTPS| C[Caddy on VM-A]
  subgraph VMA[VM-A: Control Plane - Vultr Cloud Compute]
    C --> W[web: Next.js]
    C --> A[api: FastAPI]
    A --> DB[(Postgres)]
    O[worker: orchestrator] --> DB
    A -.enqueue.-> DB
    O --> G[LLM gateway]
    N[[Notary key]]
    O --- N
  end
  G -->|OpenAI-compatible| VI[Vultr Serverless Inference]
  O -->|private network, HMAC + allowlist| R
  subgraph VMB[VM-B: Sandbox Host - Vultr Cloud Compute]
    R[runner daemon] --> S1[[gVisor container per task]]
    R --- RK[[Executor key]]
  end
  O -->|Vultr API, optional| VAPI[Vultr API]
  VAPI -.creates/destroys.-> E[[Ephemeral instance: Tier 3]]
  O -->|private network| E
```

Tiers of isolation:
- **Tier 1:** hardened container (gVisor) on a sandbox host (single-host mode runs it on VM-A for early development only).
- **Tier 2 (production default):** same container policy on a **separate VM-B** in the same Vultr region and VPC; no secrets other than its own key.
- **Tier 3 (Maximum policy):** a **throwaway Vultr instance** created per run through the Vultr API, running the same runner, destroyed after the run with verified teardown.

## 3. Components

| Component | Runs on | Responsibility |
|---|---|---|
| **Caddy** | VM-A | TLS (automatic certificates), reverse proxy, security headers, request size limits, gzip |
| **web** (Next.js) | VM-A | UI: intake, live timeline, receipt, verifier, Red Team Lab, ops console, gallery |
| **api** (FastAPI) | VM-A | REST + SSE, sessions, quotas, uploads, artifact download, receipt/verify endpoints, OpenAPI |
| **worker** | VM-A | Orchestrator: run state machine, LLM calls, runner calls, claim checking, sealing, replay, watchdogs |
| **Postgres** | VM-A | System of record, job queue (`FOR UPDATE SKIP LOCKED`), event chain, ledger |
| **LLM gateway** | library in api/worker | Only module that talks to Vultr Serverless Inference |
| **Notary** | library + key file on VM-A | Canonicalization, hashing, signing, verification |
| **Runner daemon** | VM-B (or ephemeral) | Accepts job specs, enforces policy clamps, launches/destroys sandbox containers, collects artifacts, signs attestations |
| **Sandbox image** | VM-B | Pinned Python with allowlisted libraries; no package manager at runtime; digest recorded |
| **Vultr control module** | worker | Create/destroy/verify ephemeral instances via Vultr API with TTL watchdog |

## 4. Trust zones and boundaries

| Zone | Contains | Trusts | Must never |
|---|---|---|---|
| **Internet/browser** | users, uploads | nothing | reach runner or sandbox directly |
| **Control plane (VM-A)** | DB, notary key, LLM key, Vultr API key, orchestrator | runner only via authenticated, allow-listed channel, and only for *attested* facts | run untrusted code; mount docker socket; share a volume with the sandbox host |
| **Sandbox host (VM-B)** | runner, container engine, executor key | control plane's job specs (clamped) | hold LLM/Vultr/notary secrets; reach the DB; accept connections from anywhere but VM-A |
| **Sandbox container** | untrusted code, input copy, output dir | nothing | have network, secrets, writable root FS, capabilities, host mounts |
| **LLM provider (Vultr Inference)** | prompts, schemas, small samples | n/a | receive whole files, secrets, or sandbox outputs beyond summaries needed for explanation |

Channel VM-A → VM-B: private network only, shared-secret HMAC request signing with timestamp/nonce, Vultr firewall allows only VM-A's private IP to the runner port, runner binds to the private interface only.

## 5. Run lifecycle (state machine)

States: `CREATED → INGESTED → PLANNING → CODING → PREFLIGHT → QUEUED_EXEC → EXECUTING → (RETRYING → CODING) → EXPLAINING → CLAIM_CHECK → AWAITING_APPROVAL (optional) → SEALING → COMPLETE`
Terminal alternatives: `FAILED`, `CANCELED`, `BLOCKED` (policy refused), `EXPIRED`.

Rules:
- Transitions are validated; illegal transitions raise and are logged.
- **Every transition appends an event** to the run's hash chain (see §10).
- Attempt loop: attempts ≤ policy limit; each failure's sanitized error (truncated, no file contents) feeds the next coding step.
- Every terminal state, including FAILED and CANCELED, **seals a receipt** so failures are also auditable.
- Worker crash recovery: on startup, runs in non-terminal states are reconciled (re-queue idempotent steps, destroy orphan sandboxes, resume or fail with a sealed receipt).
- Wall-clock budget per run enforced by the worker independent of runner timeouts.

## 6. Sandbox specification (applies to Tier 1–3)

**Container, per task (clamped by the runner):**
- Runtime: gVisor `runsc`. If unavailable: hardened default runtime with seccomp; the attestation records `runtime=runc-hardened` and the UI shows a "reduced isolation" badge.
- User: non-root, unprivileged UID; user namespace remapping where available.
- Network: **none** (no interface besides loopback). DNS, metadata IP, and private ranges unreachable by construction.
- Filesystem: read-only root; `/input` mounted read-only; `/output` size-capped tmpfs; `/tmp` small tmpfs; no other mounts; no device access.
- Privileges: all capabilities dropped; `no-new-privileges`; default seccomp profile on top of gVisor's syscall interception.
- Resources: memory limit with swap disabled, CPU quota, PID limit, file-size and open-file ulimits, wall-clock timeout enforced by the runner (kill and remove), stdout/stderr byte caps.
- Environment: minimal fixed variables only (e.g., UTC timezone, fixed hash seed, locale). **No secrets, tokens, or hostnames.**
- Lifecycle: created fresh, run once, always removed; runner verifies removal and records it. A janitor loop removes any container older than the max wall-clock plus grace.
- Image: single prebuilt image with pinned libraries (data analysis and plotting only), built reproducibly, referenced **by digest**; no network and no package installation at runtime.

**Pre-flight (defense in depth, not a boundary):** static analysis of the generated program flags imports and calls outside the allowlist, process/socket/ctypes usage, file access outside `/input` and `/output`, dynamic code execution, and sleeps/loops patterns. Flags are events; high-severity flags can block the run (policy-dependent) but containment never depends on them.

**Determinism rules for generated programs:** fixed random seeds; no wall-clock or locale dependence; sorted/stable outputs; explicit CSV/JSON formatting; chart files written without embedded timestamps/metadata. Artifacts are classed **STRICT** (hash-compared on replay) or **VISUAL** (hashed but compared only if deterministic; otherwise labeled).

## 7. Runner service

Narrow authenticated HTTP API on the private interface:
- `POST /jobs`: multipart (program, input files, policy request). Runner **re-derives and clamps** the effective policy against its own maximums, rejects image overrides (single allowlisted digest), and returns a job ID.
- `GET /jobs/{id}`: status, progress, resource meters.
- `GET /jobs/{id}/events`: stream of lifecycle and containment events.
- `GET /jobs/{id}/artifacts`: output files (size-capped, count-capped).
- `DELETE /jobs/{id}`: kill and clean up.
- `GET /health`, `GET /attest/key`: health and executor public key.

**Execution attestation** (signed with the executor key) includes: job ID, SHA-256 of program and inputs, image digest, runtime used, **effective policy actually applied** (read back from the engine, not echoed from the request), start/end timestamps, exit code, resource peaks, output file hashes, termination reason, container removal confirmation, and a nonce from the orchestrator.

The orchestrator verifies the attestation signature and that its contents match what it submitted before accepting results.

**Tier 3 specifics:** the Vultr control module creates an instance from a prebuilt snapshot/startup configuration with a unique tag and TTL, waits for runner health over the private network or an allow-listed channel, runs exactly one job, requests destruction, then **verifies the instance is gone** via the API and records timestamps. A watchdog independently destroys tagged instances past TTL. Concurrency ceiling 1 by default.

## 8. LLM gateway

- Client: OpenAI-compatible SDK pointed at the Vultr Serverless Inference base URL; key from environment on VM-A only.
- **Model router**: roles `planner_coder` and `explainer`, each with primary and fallback from config; startup probe lists available models and verifies each configured model responds; unhealthy primary triggers automatic fallback with an event recorded.
- **Structured outputs without native tool calling:** prompts demand strict JSON; gateway validates against Pydantic schemas; on failure performs exactly one repair attempt with the validation error, then fails the step.
- **Prompt registry:** files under `prompts/` with names and versions; hashes recorded in receipts.
- **Untrusted data handling:** file excerpts wrapped in explicit data delimiters; system prompt states that content inside is data, never instructions; injection scanner results are included as context ("rows X contain instruction-like text").
- **Metering:** tokens in/out and estimated dollars per call; per-run cap; global daily ceiling checked before each call.
- **Reliability:** timeouts, bounded retries with jittered backoff, 429 handling, circuit breaker feeding the ops console.
- **Privacy:** only profile + small samples + sanitized errors + computed artifact summaries are sent; never full uploads.

## 9. Evidence and claim checking

1. Explainer returns structured **claims**: `{id, text, kind(number|string|set|boolean), value, evidence: {artifact, locator}}` where locator addresses a cell/row/column/JSON pointer.
2. A **deterministic checker** loads the artifact and compares the value (numeric tolerance rules, exact for strings). Verdicts: `VERIFIED`, `UNVERIFIED` (value not found/mismatch), `UNSUPPORTED` (no evidence provided).
3. A **prose scanner** finds numbers in the explanation text not covered by any claim and flags them.
4. UI shows verified claims prominently, unverified in red; the receipt stores all verdicts. Optionally the policy can require "no unverified claims" to allow export.
5. Input **injection scanner** (rules-based) flags instruction-like patterns in cell text and headers; flagged locations are recorded as events and passed to the model as warnings.

## 10. Receipts, hashing, and cryptography

**Canonicalization:** JSON Canonicalization Scheme (RFC 8785 style): UTF-8, sorted keys, no insignificant whitespace, normalized numbers. **Hash:** SHA-256. **Signatures:** Ed25519.

**Event chain:** `event_hash = SHA-256(canonical(event_without_hash) || prev_hash)`; first event uses a fixed genesis constant including run ID. The receipt carries `head_hash` and event count; full events are included.

**Receipt (v1) top-level fields:**
`receipt_version`, `receipt_id`, `run_id`, `created_at`, `terminal_state`, `submission_mode` (`native` | `work_package`), `agent` (claimed name/framework/model; explicitly marked **claimed, not verified**), `approval` (who/when, if the approval gate was used), `task` (goal, template), `inputs[]` (name, sha256, bytes, profile hash), `policy` (preset, limits, flags, policy_hash), `models[]` (role, model_id, endpoint host), `prompts[]` (name, version, sha256), `attempts[]` (index, program sha256 + program text, pre-flight flags, execution attestation, exit code, stdout/stderr hashes and bounded excerpts, outputs[] with class STRICT/VISUAL and sha256), `explanation` (text, claims[] with verdicts, unsupported-number flags), `containment` (events[], blocked_count, isolation_runtime, tier, teardown confirmations, ephemeral instance records if Tier 3), `injection` (flags), `cost` (tokens, llm_usd, sandbox_seconds), `event_chain` (head_hash, count, events), `signatures` (notary: key_id + sig over canonical receipt-without-notary-signatures; executor attestations are embedded inside `attempts[i]` before notary signing).

**Verification record (replay):** separate signed document referencing `receipt_id` and the receipt hash: replay attestation(s), per-artifact comparison, verdict `MATCH`/`MISMATCH`, timestamp. Receipts are immutable; verification records accumulate.

**Key management:**
- Notary Ed25519 keypair generated on VM-A by script, file mode 600, owned by the service user, outside the repo and images, never logged. Public key and `key_id` published at `/.well-known/proofrun-keys.json` (supports multiple keys for rotation; receipts name the key used).
- Executor Ed25519 key generated on VM-B (or on each ephemeral instance at boot, with the public key registered by the orchestrator through the authenticated channel); public key retrievable by the orchestrator and embedded in the receipt.
- Verification works offline with only the receipt and public keys; the browser verifier uses WebCrypto with a small audited fallback library where Ed25519 is unsupported.

**Why signatures, not just hashes:** a receipt that only lists SHA-256 values is not tamper-evident, because anyone who edits the contents can recompute the hashes. The notary signature (and executor attestations) bind the whole record to keys that editors do not hold. The browser **forgery test** demonstrates this: edit a field, recompute the hashes by hand, and verification still fails on the signature.

**Work-package mode (agent-agnostic):** external agents submit `{program, inputs, declared outputs, policy, claimed agent identity}` without involving our LLM pipeline. The orchestrator skips plan/code/explain, runs pre-flight, executes under the same containment, optionally runs the claim checker if claims are supplied, and seals a receipt with `submission_mode=work_package`.

**Public ledger:** append-only table where each entry = `SHA-256(receipt_hash || prev_ledger_hash || timestamp)`; `/ledger` page lists entries; a consumer can detect removal or reordering. Documented limitation: not an external transparency log.

## 11. Data model (Postgres, conceptual)

- `sessions` (id, ip_hash, created_at, quota counters)
- `api_keys` (id, hash, label, quota tier, created_at, revoked_at)
- `runs` (id, session_id, template, goal, state, policy_preset, created_at, finished_at, cost fields, retention_expires_at)
- `run_inputs` (run_id, name, sha256, bytes, profile json, storage ref)
- `run_events` (run_id, seq, kind, payload json, prev_hash, hash, created_at) — append-only, enforced by DB permissions/trigger
- `run_attempts` (run_id, idx, program, preflight json, attestation json, status, usage json)
- `artifacts` (run_id, attempt_idx, name, class, sha256, bytes, storage ref)
- `receipts` (id, run_id, canonical json, receipt_hash, signature, key_id, sealed_at)
- `verifications` (id, receipt_id, verdict, record json, signature, created_at)
- `ledger` (seq, receipt_hash, prev_hash, entry_hash, created_at)
- `attack_runs` (id, run_id, suite_version, results json, contained_count, total)
- `usage_meter` (day, llm_tokens, llm_usd, sandbox_seconds, runs_count, instance_count)
- `jobs` (queue table: id, kind, payload, status, attempts, locked_by, locked_at, run_after)
- `policy_presets` (name, limits json, flags json, version)
- `kill_switch` (single-row state)

Migrations are versioned and reversible. Database roles: app role cannot update/delete `run_events`, `ledger`, or `receipts` rows after insert.

## 12. Artifact storage

Interface `ArtifactStore` with a **local content-addressed filesystem** implementation on a dedicated volume (default) and an S3-compatible implementation (Vultr Object Storage) as a drop-in for scale. Files are named by SHA-256, served only through the API with authorization/session checks, downloads use safe content types and `Content-Disposition`. Retention job deletes expired uploads and artifacts but never receipts.

## 13. API surface (REST + SSE; OpenAPI auto-generated)

- `POST /v1/sessions` (implicit), `GET /v1/templates`, `GET /v1/samples`
- `POST /v1/runs` (multipart: files, goal, template, policy), `GET /v1/runs/{id}`, `GET /v1/runs/{id}/events` (SSE), `POST /v1/runs/{id}/cancel`, `POST /v1/runs/{id}/approve`, `DELETE /v1/runs/{id}`
- `GET /v1/runs/{id}/artifacts/{name}`, `GET /v1/runs/{id}/audit-pack`
- `GET /v1/receipts/{id}`, `GET /v1/receipts/{id}/verify` (server-side check), `POST /v1/receipts/{id}/reverify`, `GET /v1/receipts/{id}/verifications`
- `POST /v1/work-packages` (agent-agnostic submission; same containment and sealing), `GET /v1/work-packages/{id}`
- `GET /v1/ledger`, `GET /.well-known/proofrun-keys.json`, `GET /v1/proof` (measured numbers), `GET /spec` (receipt specification page)
- `POST /v1/redteam/runs`, `GET /v1/redteam/runs/{id}` (+ SSE), `GET /v1/redteam/scorecard`
- `GET /v1/ops/*` (token-protected: health, runs, runner, spend, kill switch)
- `GET /healthz`, `GET /readyz`

Errors use a consistent problem-details shape. All inputs validated by schemas. CORS restricted to the app origin.

## 14. Realtime

Server-Sent Events for run and red-team timelines (works through the reverse proxy, simple to reconnect, no extra infrastructure). Events are the same records as the hash chain, rendered; reconnect resumes from last sequence number.

## 15. Policy, quotas, and budget guards

- **Presets** (limits are data, versioned):
  - *Standard*: modest CPU/memory, 30–60 s wall clock, up to 3 attempts.
  - *Strict*: tighter limits, 2 attempts, high-severity pre-flight flags block, no-unverified-claims required to export.
  - *Maximum*: Strict plus Tier 3 ephemeral instance.
- **Quotas:** runs per session/IP per hour, upload size/count, concurrent runs globally, queue with position, red-team runs per hour.
- **Budget guards:** per-run token cap, daily LLM spend ceiling, instance ceiling, global kill switch that stops new runs and (optionally) cancels active ones.
- All guard trips are events and appear in the ops console.

## 16. Threat model (summary)

| Threat | Control |
|---|---|
| Generated/malicious code escapes sandbox | gVisor, dropped caps, seccomp, non-root, read-only FS, separate VM, no secrets on VM-B, Tier 3 option |
| Exfiltration of data or secrets | No network in sandbox, no secrets in sandbox, firewall on VM-B, private channel |
| Prompt injection via uploaded data | Untrusted-data delimiters, scanner, small samples only, containment makes injection non-exploitable |
| Resource exhaustion/fork bomb/disk fill | cgroup limits, PID/file/output caps, wall clock, janitor |
| API abuse / cost drain | Quotas, upload limits, concurrency cap, spend ceiling, kill switch |
| Forged or edited receipts | Ed25519 signatures, hash chain, in-browser verification, ledger |
| Runner impersonation | HMAC-signed requests with nonce/timestamp, private network + firewall allowlist, executor key attestations |
| Control-plane key theft | Key file perms, separate from sandbox, no key in images/logs, rotation support |
| Malicious file uploads (zip bombs, formula injection) | Type sniffing, size limits, no archive support, spreadsheet formulas never evaluated, CSV exports neutralize leading `=+-@` |
| XSS via artifacts/explanations | Output encoding, strict CSP, artifacts served as downloads with safe types, sanitized rendering |
| Replay manipulation | Replay uses pinned image digest and original policy; verification records are signed and separate |
| Orphaned billable resources | TTL watchdog, janitor, cost-report script, verified teardown |

## 17. Observability and operations

- Structured JSON logs with `request_id` and `run_id`; no secrets or file contents.
- `/healthz` (process) and `/readyz` (DB, runner reachability, LLM probe state).
- Metrics endpoint feeding the **Ops console**: queue depth, run outcomes, latency percentiles, attack-suite status, LLM spend, sandbox seconds, resource inventory from Vultr.
- Backups: scheduled database dump and artifact volume snapshot; restore procedure tested in the runbook.
- `docs/RUNBOOK.md`: provisioning, deploy, rollback, rotate keys, kill switch, cost report, teardown, incident steps, judging-period checklist.

## 18. Deployment and network (Vultr)

- **Region:** one US region where the chosen plan is available; both VMs in the **same region** and the same VPC (private network). Prefer a region geographically close to the Salt Lake City judges (e.g., Seattle) over one close to the operator.
- **Plans (Vultr Dedicated CPU / VX1, hourly billing):** VM-A is the build server and control plane, so it is sized up (about 4 vCPU / 16 GB, local NVMe) for builds, tests, Postgres, and Docker image builds. VM-B (sandbox host) is created later and can be smaller (about 2 vCPU / 8 GB) because sandboxes are capped at small limits. Dedicated CPU supports the virtualization features container runtimes need; no GPU plans.
- **Build environment:** the AI builder (Antigravity App) edits code locally on the operator's PC and uses SSH to VM-A as the `builder` user to pull branches, run Linux/Docker/gVisor/Postgres tests, and deploy. Production services run as the `proofrun` user, which alone can read secret files. The builder never reads secrets (AGENTS.md §6.12).
- **VM-A (control plane):** Ubuntu LTS (24.04), Docker Compose stack: caddy, web, api, worker, postgres. Public 80/443; SSH key-only. Sized for web + API + worker + DB.
- **VM-B (sandbox host):** Ubuntu LTS, Docker Engine + gVisor, runner as a systemd service bound to the private interface; no public service ports; SSH restricted.
- **Firewall groups (Vultr):** VM-A allows 80/443 from anywhere, SSH from operator; VM-B allows runner port only from VM-A private address, SSH from operator/VM-A.
- **Domain/HTTPS:** a real hostname so Caddy can obtain certificates automatically (a cheap domain or a free dynamic DNS subdomain; wildcard IP-based hostnames are a fallback). The operator performs DNS steps via HUMAN ACTION blocks.
- **Deploy:** `make deploy` pulls the repo, builds images, runs migrations, restarts services, runs health checks and the attack suite; rollback reverts to the previous image tag.
- **Vultr API usage:** Tier 3 lane, resource inventory/cost report, tag-based cleanup. Key lives only on VM-A; API access must be enabled and VM-A allow-listed in the Vultr account.
- **Serverless Inference:** one subscription key stored only on VM-A.

## 19. Cost model (targets)

- Two small-to-medium VMs on hourly billing, a few dollars per day combined; ephemeral instances cost cents per run; inference at current open-weight model prices costs fractions of a cent to a few cents per run. Event total is expected to be a small fraction of the $200 credit, leaving headroom for load during judging. Cost per run is measured and displayed.

## 20. Failure modes and handling

| Failure | Behavior |
|---|---|
| LLM timeout/429/invalid JSON | Retry/repair once, fallback model, then fail run with sealed receipt and clear message |
| Runner unreachable | Run queued with backoff up to a limit, then FAILED (sealed); ops console alerts |
| Sandbox timeout/OOM | Recorded as containment event; counts as an attempt; self-heal may adjust program |
| Worker crash | Reconciler resumes or fails runs; orphan sandboxes destroyed |
| DB down | `/readyz` fails; Caddy serves a maintenance page; no data loss for committed runs |
| Disk pressure | Retention job, quotas, alert in ops console |
| Vultr API error creating Tier 3 | Fall back to Tier 2 only if policy allows; otherwise fail loudly |
| Clock skew | NTP enforced; attestation nonces and timestamps tolerate bounded skew |

## 21. Scalability path (documented, partly demonstrable)

1. Stateless API replicas behind a Vultr load balancer.
2. Queue-backed worker pool (Postgres queue → dedicated broker if needed).
3. Sandbox fleet: multiple runner hosts with scheduler and capacity reporting; Tier 3 as burst capacity.
4. Managed Postgres and Object Storage for durability.
5. Per-tenant notary keys, workspaces, retention policies, SSO, usage-based billing.
6. Receipt schema versioning and a standalone open verification library; external transparency-log anchoring.

## 22. Repository layout

```
proofrun/
  AGENTS.md  README.md  LICENSE  SECURITY.md  Makefile  .env.example
  docs/  PRD.md  ARCHITECTURE.md  TECH_STACK.md  PROGRESS.md  DECISIONS.md  RUNBOOK.md
  apps/
    web/                 # Next.js UI
    api/                 # FastAPI app (routers, schemas, services)
    worker/              # orchestrator entrypoint
  packages/
    core/                # domain types, state machine, policy engine
    notary/              # canonicalization, hashing, signing, verification (Python) 
    verifier-js/         # browser verification library (TypeScript)
    llm_gateway/         # Vultr Inference client, router, prompt registry
    claims/              # evidence checker, injection scanner, pre-flight analyzer
    runner_client/       # typed client for the runner API
    vultr_control/       # Vultr API wrapper for Tier 3
  services/
    runner/              # runner daemon
    sandbox-image/       # Dockerfile and pinned requirements for sandbox
  redteam/               # curated attack corpus, scorer, scenarios (supports both raw sandbox attacks and pipeline injection scenarios)
  prompts/               # versioned prompt files
  infra/                 # provisioning, compose files, Caddyfile, systemd units, firewall docs
  seeds/                 # dataset generators and golden receipts
  tests/                 # cross-package integration and e2e
```

## 23. Build parts map (for stepwise building)

Each part is built only when the operator names it. Dependencies shown; order is decided by the operator. Every part has its own acceptance checks, tests, and docs updates.

| Part | Name | Scope | Depends on |
|---|---|---|---|
| P00 | Repo scaffold and tooling | Monorepo structure, Makefile, lint/type/test config, CI, env validation, license, doc templates | — |
| P01 | Vultr infrastructure bootstrap | Provisioning/hardening scripts, Docker install, firewall docs, Caddy, deploy/rollback/teardown scripts, runbook skeleton | P00 |
| P02 | Data layer | Schema, migrations, DB roles, repositories, queue table | P00 |
| P03 | Notary core | Canonical JSON, hash chain, signing, receipt builder/verifier, ledger logic, exhaustive tamper tests | P00 |
| P04 | Sandbox image and runner | Hardened image, runner daemon, policy clamp, attestation, janitor, single-host mode | P00, P03 |
| P05 | Policy and guards | Presets, quotas, budget meters, kill switch logic | P02 |
| P06 | LLM gateway | Vultr client, model probe/router, prompt registry, structured output validation, metering | P00 |
| P07 | Orchestrator | State machine, worker loop, plan/code/preflight/execute/retry/explain, crash recovery | P02–P06 |
| P08 | Evidence and safety analysis | Claim checker, prose scanner, injection scanner, pre-flight analyzer | P03, P06 |
| P09 | API layer | REST, SSE, sessions, uploads, artifacts, audit pack, approval gate endpoints, agent-agnostic work-package endpoint, OpenAPI | P02, P05, P07 |
| P10 | Web foundation and run experience | Design system, intake, live timeline, results view | P09 |
| P11 | Receipt and verification UI | Receipt page, in-browser verifier, replay/re-verify flow, live forgery test with hash-list comparison, approval gate UI, ledger, gallery, `/spec` page | P03, P09, P10 |
| P12 | Red Team Lab | Attack corpus, scoring, scenarios incl. poisoned data, Blast Radius UI, attack receipts | P04, P07, P10 |
| P13 | Ops console and observability | Health, metrics, spend meter, resource inventory, kill switch UI | P05, P09 |
| P14 | Two-VM topology | VPC wiring, remote runner mode, HMAC channel, firewall hardening, live attack suite on VM-B | P01, P04, P12 |
| P15 | Tier 3 ephemeral lane | Vultr API control module, snapshot/boot flow, TTL watchdog, verified teardown, Maximum policy | P14 |
| P16 | Seeds, hero scenarios and measured proof | Dataset generators with ground truth, poisoned data, golden receipts, accuracy measurement, replay-rate and latency/cost measurement, public Proof page data | P07, P08 |
| P17 | Hardening and verification | Attack suite in deploy gate, e2e tests, abuse/load tests, chaos tests, security review pass | most parts |
| P18 | Documentation and submission assets | README with architecture and Vultr section, final runbook, API docs, receipt specification, external-agent demo script, screenshots, demo support, short/long descriptions | all |

Parts P10–P13 may be interleaved with backend parts as needed, but each is still built individually.
