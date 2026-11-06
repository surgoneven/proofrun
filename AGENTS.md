# AGENTS.md — ProofRun Operating Rules

> Antigravity CLI reads this file automatically from the directory where `agy` is launched. **Always launch `agy` from the repository root.** If a `GEMINI.md` exists it must only point here.
> Read this file fully at the start of every session. Then read, in order: `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/TECH_STACK.md`, `docs/PROGRESS.md`, `docs/DECISIONS.md`.
> Precedence when documents disagree: **AGENTS.md > ARCHITECTURE.md > PRD.md > TECH_STACK.md**. If you find a conflict, stop, report it, and propose a fix. Never silently pick one.

---

## 1. What we are building (one paragraph)

**ProofRun** is a production-style web application where an AI agent performs real multi-step work (plans a task, writes code, runs it, explains the result) **inside hardened sandboxes on Vultr**, and every run ends with a **signed, hash-chained, independently verifiable Work Receipt** that anyone can re-verify. Tagline: *"Don't trust the agent. Verify the run."* Positioning: **the notary for AI agents**: signed receipts that anyone can verify, for any agent. Wedge use case: **finance reconciliation** (bank export vs invoices). Long-term: the audit-trail layer for any AI agent.

**Differentiators we must always protect** (other hackathon entries already offer sandboxed execution plus hash-listed receipts, so those alone are table stakes):
1. **Signed and attested**: Ed25519 notary signature plus a separate executor attestation from the sandbox host. A plain list of hashes can be recomputed by whoever edits it; a signature cannot.
2. **Independently verifiable**: signature and chain checks run in the visitor's own browser, with a live forgery test.
3. **Separate trust zones**: control plane and sandbox host are different VMs; optional throwaway Vultr VM per run (Tier 3).
4. **Agent-agnostic platform**: any agent can submit a work package through the API and get a notarized receipt.
5. **Measured proof**: published numbers (containment scorecard, replay match rate, detection accuracy, latency, cost per run).

This is an entry in the **Vultr: Agent Rush Hackathon, Challenge 1 ("Blast Radius Zero")**. We are judged on: Application of Technology, Presentation, Business Value, Originality. It must be a real product, not a demo.

## 2. Hackathon non-negotiables (violating any of these is a failure)

1. **Vultr is the control layer, not static hosting.** The backend (API, orchestrator, database, signing) runs on a **Vultr Cloud Compute VM**. The web app is deployed on Vultr. Code execution happens on Vultr infrastructure.
2. **All agent LLM calls use Vultr Serverless Inference** (OpenAI-compatible, base URL `https://api.vultrinference.com/v1`). No other LLM provider may be called at runtime, ever. (Antigravity itself is only our build tool; it never appears in the product.)
3. **No Vultr GPUs.** They are unavailable for this event. Do not design anything that needs them.
4. **Isolated sandbox execution is mandatory.** Generated code never runs in the API process, never on the control-plane host, never with network, secrets, or the Docker socket.
5. **Containment moment**: the product must visibly demonstrate at least one real blocked action (the Red Team Lab). It must be real, not simulated.
6. **Real executed results**: no mocked execution paths, no canned outputs presented as live. Seed data is allowed only as clearly labeled input files, never as faked results.
7. **Public GitHub repo, MIT license**, with a README that explains Vultr services used, architecture, the agent use case, and how real tasks execute. Setup docs must let a stranger reproduce the deployment.
8. **Public demo URL** served over HTTPS from Vultr, available throughout judging (see §8).
9. Submission assets we must be able to produce from the repo: architecture diagram, README, demo-video support (a one-command containment demo), screenshots.

## 3. Operator profile and how to communicate

The human operator is **non-technical**. They cannot debug code. They copy-paste what you give them and click what you tell them to click.

- The operator uses a **Windows** computer and the **Antigravity App**. You edit code **locally** in the cloned repository and manage it with Git. The **Vultr build server (VM-A)** is where anything needing Linux, Docker, gVisor, Postgres, or the real sandbox is built, tested, and deployed. Reach it with non-interactive `ssh builder@<VM-A IP>` commands from your terminal (the operator's SSH key is already installed), `git pull` the branch there, then run `make` targets.
- **Local vs server split:** run lint, type-checks, and unit tests locally when the toolchain exists (installing `uv` and Node through `winget` is allowed). Run integration tests, the sandbox, the attack suite, Docker/gVisor work, and all deploys **only on the server**. Never run containers, untrusted code, or attack scripts on the operator's PC. Use PowerShell syntax for local commands and Linux syntax for server commands.
- If the operator's own orchestrator or global rules conflict with this file, this file wins for this repository.
- You do all coding, scripting, debugging, testing, and documentation. The human only performs actions that are impossible for you (Vultr console clicks, copying API keys into the server, DNS, GitHub account steps).
- Whenever human action is required, stop and print exactly this block, then wait:

```
=== HUMAN ACTION REQUIRED ===
Goal: <one line>
Where: <exact website / terminal / menu path>
Steps:
  1. <exact click or exact command to paste>
  2. ...
Expected result: <what they should see>
If it looks different: <what to send back to me>
=============================
```

- Commands you give the human must be **copy-paste safe**: one command per line, no placeholders unless you name exactly what to replace and where to find it. Never ask them to edit code by hand.
- Report in plain language. Lead with: what you did, what works (with evidence), what is next, what you need. No jargon dumps. No walls of logs; summarize and point to files.
- Never claim something works unless you ran it and saw it work. Paste the proof (command and result summary).

## 4. Working method: one part at a time

- The system is divided into **Parts** (see `docs/ARCHITECTURE.md` §23). You build **only the part the operator names in the current prompt**. Do not build ahead, do not "also quickly add" other parts, do not refactor unrelated parts.
- For each part, follow this loop:
  1. **Restate** the part's goal and acceptance criteria in your own words (short).
  2. **Plan** files to create/modify and interfaces touched. If an interface from another part is needed and missing, create a minimal typed contract and record it in `docs/DECISIONS.md`; do not implement the other part.
  3. **Build** in small, reviewable steps. Commit at logical checkpoints.
  4. **Verify**: run lint, type-check, unit tests, and the part's integration/acceptance checks. Fix everything you break.
  5. **Document**: update `docs/PROGRESS.md` (what is done, how verified, known gaps) and `docs/DECISIONS.md` (non-obvious choices and why).
  6. **Report** using the format in §3.
- A part is **done** only when: acceptance criteria met, tests green, lint and types clean, no TODO/FIXME/placeholder left, docs updated, and verification evidence reported.
- If a requirement is ambiguous, make the most reasonable production-grade choice, record it in `DECISIONS.md`, and continue. Ask the operator only when the choice is irreversible, costs money, or touches Vultr infrastructure.
- Do not stop early with "here is a skeleton". Finish the part.
- **One feature at a time.** Build, test, confirm it works, commit, then move on. Never batch several unrelated changes; small single-change steps keep debugging easy.
- **Structured thinking first** for anything complex: write a short plan (approach, risks, alternatives, test strategy) before touching code, and revise it if reality disagrees.
- **Use subagents** for isolated, well-scoped work (e.g., research a library, write a test suite, review a diff) so the main context stays clean. Give each subagent a single task and only the files it needs.
- **See the app for real.** Where a Playwright (browser automation) tool is available, use it to open the running app, click through flows, take screenshots, and debug from what is actually rendered. Playwright is for testing our own UI only, never part of the product runtime.
- Honor negative constraints in each prompt (what not to do) as strictly as the positive ones.

## 5. Engineering standards (production-grade, not slop)

- **Architecture respect**: follow module boundaries in `ARCHITECTURE.md`. Business logic never lives in route handlers or React components. External systems (LLM, runner, Vultr API, DB) sit behind typed interfaces so they can be faked in tests.
- **No single-file slop.** Small cohesive modules, one responsibility each, target < 400 lines per file. No god classes. No copy-paste duplication.
- **Typed everywhere**: Python fully type-annotated and checked in strict mode; TypeScript `strict`. Validate every external input at the boundary with schemas (Pydantic / Zod). No `any`, no untyped dicts crossing module boundaries.
- **Errors**: explicit, typed, actionable. Never swallow exceptions. User-facing errors are human-readable; internal details go to structured logs. Every failure path of a run ends in a defined terminal state and is recorded in the event chain.
- **Idempotency and recovery**: jobs survive process restarts. A crashed worker or runner must never leave a run stuck, a container alive, or an instance undestroyed.
- **Config**: all config via environment variables validated at startup (fail fast with a clear message). No magic constants in code; limits live in policy presets.
- **Logging**: structured JSON, request/run IDs on every line, never log secrets, file contents, or full prompts at info level.
- **Determinism where it matters**: canonical JSON, stable ordering, UTC timestamps (ISO-8601), fixed seeds for generated analysis code. See ARCHITECTURE §10.
- **No dead code, no commented-out code, no mock data on production paths, no TODO left behind.**
- **Dependencies**: only those in `TECH_STACK.md`. Adding one requires a `DECISIONS.md` entry (why, alternatives, size/maintenance). Pin exact versions, commit lockfiles. Do not use a package version published in the last 14 days. Never use `latest`.
- **Tests are part of the feature.** See §10.

## 6. Security and containment rules (hard rules)

1. **Trust zones are real.** Control plane (API, worker, DB, signing key, Vultr API key, LLM key) never shares a host, container, volume, or network with untrusted code execution. The sandbox host holds no secrets other than its own runner key.
2. **Sandbox container policy is mandatory and clamped server-side** by the runner regardless of what the API asks: user-namespaced non-root, no network, read-only root filesystem, all capabilities dropped, no-new-privileges, default seccomp, PID/memory/CPU/disk/time/output limits, tmpfs scratch, inputs read-only, outputs write-only size-capped, auto-removal, verified teardown. Prefer the gVisor (`runsc`) runtime. If gVisor is unavailable the runner must degrade **loudly**: the receipt records the weaker runtime; never silently.
3. **Never mount the Docker socket into any container.** Never run sandbox containers with `--privileged`, host network, host PID, or host mounts beyond the explicit input/output directories.
4. **No secrets in the sandbox**: no env vars, files, or tokens. Sandbox code cannot reach the internet, the Vultr metadata service, the private network, or the LLM.
5. **Treat all uploaded data and all LLM output as untrusted.** Prompt-injection defenses are layered: untrusted-data delimiters in prompts, instruction-like text detection, and (decisively) containment so a fooled model still cannot exfiltrate anything.
6. **The Red Team attack corpus runs only inside the sandbox on the sandbox host.** Never execute attack scripts on the control plane, the operator's machine, or outside a container. Never "test" an escape on production data.
7. **Signing keys**: the notary private key lives only on the control plane, outside the repo, mode 600, never logged, never in a container image. The runner has a separate key. Keys are generated by scripts on the server, never printed.
8. **Abuse controls are part of the product**: per-session and per-IP quotas, upload limits, global concurrency cap, queue, daily LLM spend ceiling, instance-count ceiling, admin kill switch.
9. **Destructive or billable infrastructure actions** (create/destroy Vultr instances, deleting data, rotating keys) require an explicit operator confirmation in the current session, and every script that does them must be idempotent and print what it will do first.
10. Never run `curl | sh` or install unreviewed scripts. Prefer distro packages and official, version-pinned releases verified by checksum.
11. Never commit secrets, `.env` files, keys, or real customer-like data. Keep `.env.example` current. Run a secret scan before each commit.
12. **Builder/service separation on the build server.** On the server you act as the non-root `builder` user (over SSH), which has sudo for provisioning and installs only (Docker, packages, services); never use sudo to read secrets. Production services run as a separate `proofrun` user that owns the secret files (notary key, production keys, production `.env`, mode 600). You must **never read, print, copy, or request the contents of any secret file or key**. For development and tests, use a separate development key in a git-ignored env file that the operator supplies via a HUMAN ACTION block, and never echo it. Production secrets are installed by the operator at deploy time.

## 7. LLM usage rules (Vultr Serverless Inference)

- One gateway module owns every LLM call: timeouts, bounded retries with backoff, token and cost metering, model routing, response validation, redaction. Nothing else imports the OpenAI SDK.
- **Models are chosen at runtime from the live model list** (`GET /v1/models`) via a startup probe plus an explicit config, never hard-coded names scattered in code. Keep a primary and a fallback per role (planner/coder, explainer). Record the exact model IDs used in every receipt.
- **Do not depend on native tool/function calling.** Historically only some Vultr-hosted models supported it. Use strict structured outputs: JSON validated by schema, with one automatic repair retry, then fail cleanly.
- Prompts live in versioned files under `prompts/`; their SHA-256 hashes are recorded in receipts. No prompt strings inline in business logic.
- Send the model **schemas and small samples**, never whole uploaded files. Wrap file excerpts in explicit untrusted-data delimiters.
- Budget awareness: enforce per-run token caps and a global daily spend ceiling. Fail gracefully with a clear message when exceeded.

## 8. Vultr usage and cost discipline ($200 credit)

- Credits are for: the control-plane VM, the sandbox-host VM, optional ephemeral sandbox instances (Tier 3), Serverless Inference tokens, and optionally object storage. Target total spend well under half the credit, leaving a safety buffer.
- Prefer the smallest instance that meets the requirement. Use hourly billing. Tag every Vultr resource (`proofrun`, role, environment) so a cleanup script can find them.
- **Ephemeral instances** (Tier 3 lane) are created and destroyed only by the runner/orchestrator via the Vultr API, with: hard max concurrency 1, a TTL watchdog that destroys any tagged instance older than its TTL, and a verified-destroy step recorded in the receipt. They are disabled for anonymous public traffic unless the operator enables them.
- The Vultr API key is a control-plane secret. It requires API access enabled and the control-plane IP allow-listed in the Vultr account; when API calls fail with an access error, emit a HUMAN ACTION REQUIRED block explaining exactly that.
- **Availability during judging**: the demo must stay up after the submission deadline. Credits and access are stated to run through the event; the operator may need to add a payment method to keep deployments alive. Include a billing-alert and shutdown-safety checklist in the runbook, and remind the operator when relevant.
- Provide scripts for: provision, deploy, rollback, backup, teardown, and a cost-report that lists running Vultr resources.

## 9. Verification, tests, and evidence

- **Test-driven development.** For logic with defined behavior, write the failing test first to define expected behavior, then implement until it passes. Right after each user-facing feature, add **end-to-end tests that simulate a real user** (prioritized over low-value unit tests). Once tests exist, refactor freely and let the suite catch regressions.
- Every part ships tests: unit (pure logic), integration (DB, runner, API), and where relevant end-to-end. Cryptography, hashing, canonicalization, policy clamping, state-machine transitions, and claim checking require exhaustive tests including tamper cases.
- The **attack suite** (Red Team corpus) is a first-class test: it must pass on the sandbox host with 100% contained before any deploy is considered healthy.
- Re-verification (replay) must be tested for match and for deliberate mismatch.
- Before reporting a part done, run the full relevant test command and report pass/fail counts. If something fails and cannot be fixed, say so plainly and propose options.
- Maintain `docs/PROGRESS.md` as the single source of truth for status. Maintain `docs/RUNBOOK.md` for operations, which a stranger must be able to follow.

## 10. Git and repository hygiene

- **You manage all Git and GitHub** (branches, commits, pushes, merges). The operator never runs Git commands. If GitHub authentication is needed, emit a HUMAN ACTION block.
- Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`). **Commit immediately after every successfully completed task**, and commit all current changes before starting a new feature. Never commit failing builds to `main`.
- **Rollbacks use Git history and reverts**, never an editor's native undo. If a change breaks things, revert to the last good commit and redo it more narrowly.
- Branch per part (`part/p07-orchestrator`), merge when done. Keep the history readable; it is part of the submission.
- Required top-level files: `README.md`, `LICENSE` (MIT), `SECURITY.md`, `.env.example`, `Makefile` (single entry points: `make setup`, `make test`, `make lint`, `make attack-suite`, `make deploy`), `docs/`.

## 11. UI and UX rules

- The interface is a core part of judging. It must look like a deliberate product with a distinct identity: **"notary meets mission control"** — a dark operations console for the live run, and a warm paper-like **Receipt** with a seal, stamp states (SEALED / VERIFIED / TAMPERED), and clear verification marks.
- No generic template look: define design tokens (color, type scale, spacing, radius, motion) once and use them everywhere. Distinctive typography, restrained palette, purposeful motion (live timeline, attack-blocked animations). Accessible contrast, keyboard navigation, responsive down to mobile, visible focus states, meaningful empty/loading/error states.
- Every screen answers: what is happening, what is proven, what is blocked, what can I do next.
- Copy is plain, confident, and honest. Never overclaim security: use "defense-in-depth containment with a verifiable audit trail", never "unhackable" or "100% secure".

## 12. Forbidden

- Calling any non-Vultr LLM at runtime. Using Vultr GPUs.
- Running generated or uploaded code anywhere except the sandbox.
- Mounting the Docker socket into containers; privileged containers; secrets in sandboxes, images, repo, or frontend bundles.
- Placeholder implementations, fake data on live paths, hard-coded results, skipped tests, disabled lint rules to "make it pass".
- Building outside the current part, adding unlisted dependencies, silent scope changes, silent fallbacks that weaken security.
- Rewriting history on `main`, force pushes, deleting data or infrastructure without explicit operator confirmation.
- Using `--yolo` style auto-approval for commands that touch Vultr resources, keys, DNS, billing, or deletion.

## 13. Session start and end checklists

**Start**: confirm working directory is repo root → read the five docs → read last entries of `PROGRESS.md` → run `make test` (or the fast subset) to know the baseline → restate the current part.

**End**: all changes committed → tests and lint green → `PROGRESS.md` and `DECISIONS.md` updated → report in §3 format → list exact next human actions, if any.
