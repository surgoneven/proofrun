# DECISIONS.md — ProofRun Architectural Decision Records (ADR)

This document tracks non-obvious engineering and architectural decisions made for ProofRun, as required by `AGENTS.md §4`.

---

## ADR-001: Monorepo Tooling — `uv` for Python and `pnpm` for TypeScript

- **Date:** 2026-11-07
- **Context:** ProofRun requires backend Python services (`api`, `worker`, `runner`) and a modern TypeScript frontend (`web`, `verifier-js`). Fast, reproducible builds are required on both Windows developer PCs and the Ubuntu VM.
- **Decision:** Use `uv` workspace for Python packaging and lockfile management; use `pnpm` with workspace packages for TypeScript.
- **Why:** `uv` is order-of-magnitude faster than standard `pip` or `poetry`, provides single-file static lockfiles (`uv.lock`), and is supported natively across Ubuntu and Windows. `pnpm` enforces strict dependency trees, avoiding phantom dependencies.
- **Consequences:** Developers and CI must have `uv` installed (`curl -LsSf https://astral.sh/uv/install.sh | sh`).

---

## ADR-002: Docker + gVisor (`runsc`) for Sandbox Isolation

- **Date:** 2026-11-07
- **Context:** Challenge 1 ("Blast Radius Zero") requires strict sandbox isolation. We evaluated Firecracker microVMs, microsandbox, WebAssembly (Wasm), and Docker + gVisor.
- **Decision:** Use Docker Engine with gVisor (`runsc`) as the default registered isolation runtime. Fall back to hardened `runc` with strict seccomp only with loud receipt degradation.
- **Why:** gVisor provides an unprivileged user-space kernel (written in Go) that intercepts all Linux syscalls from the guest Python program, preventing kernel privilege escalation and escape. Docker is the hackathon organizers' officially recommended toolchain, ensuring seamless automation by AI builders without nested virtualization hardware dependencies.
- **Consequences:** VM instances must have virtualization extensions or run in Dedicated CPU mode.

---

## ADR-003: Two-VM (Tier 2) Topology from Day 1 (Supersedes Single-Host Bootstrap)

- **Date:** 2026-11-07 (Amended)
- **Context:** ProofRun requires strict separation of trust zones (Differentiator 3). The operator approved provisioning both the control plane (`64.177.12.214`) and dedicated sandbox host (`45.76.31.120`) from Day 1.
- **Decision:** Build and operate directly in Two-VM mode (Tier 2) from Day 1. The control plane runs trusted services; the sandbox host executes untrusted code under gVisor. All work receipts record `tier: 2`.
- **Why:** Delivers real physical trust zone separation immediately. Prevents any architectural debt of running untrusted code on the control plane. P14 is folded directly into P01 (infra provisioning & firewalls) and P04 (remote runner & HMAC authentication).
- **Consequences:** P14 is folded into P01 and P04. Work receipts record `tier: 2`.

---

## ADR-004: Asymmetric Ed25519 Signatures over Plain Hash Lists

- **Date:** 2026-11-07
- **Context:** Other hackathon entries provide lists of SHA-256 hashes of execution artifacts.
- **Decision:** ProofRun Work Receipts MUST be digitally signed with an Ed25519 private key held only by the control plane, supplemented by an executor attestation signed by the sandbox host.
- **Why:** Anyone who tampers with a plain hash list can simply recompute the SHA-256 hashes of their modified text. A cryptographic digital signature cannot be forged without holding the private key. This is demonstrated live in the browser Forgery Test.
- **Consequences:** Requires `cryptography` in Python and `@noble/ed25519` in TypeScript.

---

## ADR-005: Client-Side In-Browser Verification with WebCrypto

- **Date:** 2026-11-07
- **Context:** A verification feature that relies on sending the receipt back to the ProofRun server to check validity defeats the purpose of independent verification.
- **Decision:** The `/receipts/[id]` page executes the full signature, hash-chain, and attestation checks directly inside the visitor's browser using WebCrypto and `@proofrun/verifier-js`.
- **Why:** Proves zero trust: visitors verify the receipt locally on their own device even if the ProofRun backend server is powered off.
- **Consequences:** The verification library must be bundled into the client bundle and adhere strictly to RFC 8785 canonicalization.

---

## ADR-006: PostgreSQL-Backed Job Queue via `SKIP LOCKED`

- **Date:** 2026-11-07
- **Context:** Need asynchronous background worker coordination for orchestrating multi-stage runs and retries. Evaluated Redis/Celery, RabbitMQ, and PostgreSQL.
- **Decision:** Implement the background task queue directly inside PostgreSQL using `SELECT ... FOR UPDATE SKIP LOCKED`.
- **Why:** Eliminates the operational complexity, memory footprint, and failure modes of operating Redis or RabbitMQ on VM-A. PostgreSQL is already our system of record.
- **Consequences:** Worker processes poll the `jobs` table asynchronously every 1 second.

---

## ADR-007: Agent-Agnostic Work Package API (`POST /v1/work-packages`)

- **Date:** 2026-11-07
- **Context:** ProofRun positioning is the "notary for AI agents". If the system only executes its own internal LLM agent, it cannot serve as an audit layer for external frameworks.
- **Decision:** Implement a dedicated API endpoint allowing any external agent (LangChain, AutoGen, CrewAI, or standalone Python script) to submit `{program, inputs, declared_outputs}` and receive a notarized Work Receipt.
- **Why:** Solidifies Differentiator 4 and expands ProofRun from a single-app finance tool to a universal audit-trail platform.
- **Consequences:** Receipts distinguish between `submission_mode: "native"` and `submission_mode: "work_package"`.

---

## ADR-008: Dedicated Sandbox Host (`proofrun-sandbox`) and Firewall-Restricted Topology

- **Date:** 2026-11-07 (Amended)
- **Context:** Operator decision on physical infrastructure topology, trust zone separation, and runtime environments.
- **Decision:** Docker Engine is deployed on BOTH servers with strict role separation:
  1. **Control plane (`64.177.12.214`):** Runs Docker Engine + Docker Compose ONLY for trusted services (`caddy`, `web`, `api`, `worker`, `postgres`). It never runs sandbox containers, untrusted code, or gVisor. All control-plane secrets (database credentials, notary private key, Vultr Inference API key) reside here under the unprivileged `proofrun` user.
  2. **Sandbox host (`proofrun-sandbox` at `45.76.31.120`):** Runs Docker Engine + gVisor (`runsc`) + runner daemon, and nothing else. It holds no LLM key, no notary key, and has no database access.
  3. **Network & Firewall:** No VPC. The runner listens on public port 8080 allowed ONLY from `64.177.12.214/32` via Vultr firewall and local `ufw`, authenticated with HMAC-SHA256 (timestamp + nonce).
  4. **Public HTTPS:** `https://64-177-12-214.sslip.io` with Caddy automatic TLS on ports 80/443.
  5. **Tiering & Plan Fold:** Work receipts record `tier: 2` from Day 1. P14 is folded directly into P01 (infra provisioning & firewalls) and P04 (remote runner & HMAC authentication).
- **Why:** Physical separation ensures the control plane holds credentials and never executes untrusted code, while the sandbox host holds zero secrets and executes all user and agent-generated code inside gVisor containers.
- **Consequences:** P14 is folded into P01 and P04. The runner daemon on 45.76.31.120 requires HMAC request authentication and Vultr firewall restriction allowing access solely from 64.177.12.214.

---

## ADR-009: Pinned Package Dependency Manifest (14-Day Rule Compliant)

- **Date:** 2026-11-07
- **Context:** `TECH_STACK.md §1` mandates pinning exact dependency versions in lockfiles and applying the 14-day rule (no package versions published in the last 14 days before 2026-11-07, i.e. cutoff 2026-10-24).
- **Decision:** Pinned exact stable versions for all Python workspace packages and Next.js frontend packages.
- **Resolved Package Manifest:**

| Ecosystem | Package | Pinned Version | Published | 14-Day Compliant |
|---|---|---|---|---|
| Python | `fastapi` | `0.115.4` | 2024-10-22 | Yes |
| Python | `uvicorn` | `0.32.0` | 2024-10-18 | Yes |
| Python | `pydantic` | `2.9.2` | 2024-09-17 | Yes |
| Python | `pydantic-settings` | `2.6.0` | 2024-10-12 | Yes |
| Python | `sqlalchemy` | `2.0.36` | 2024-10-16 | Yes |
| Python | `asyncpg` | `0.30.0` | 2024-10-21 | Yes |
| Python | `alembic` | `1.13.3` | 2024-09-24 | Yes |
| Python | `structlog` | `24.4.0` | 2024-08-14 | Yes |
| Python | `httpx` | `0.27.2` | 2024-09-02 | Yes |
| Python | `openai` | `1.52.2` | 2024-10-22 | Yes |
| Python | `cryptography` | `43.0.3` | 2024-10-21 | Yes |
| Python | `python-multipart` | `0.0.12` | 2024-10-06 | Yes |
| Python | `pandas` | `2.2.3` | 2024-09-20 | Yes |
| Python | `openpyxl` | `3.1.5` | 2024-06-21 | Yes |
| Python | `docker` | `7.1.0` | 2024-06-20 | Yes |
| Python | `pytest` | `8.3.3` | 2024-09-09 | Yes |
| Python | `pytest-asyncio` | `0.24.0` | 2024-08-22 | Yes |
| Python | `ruff` | `0.7.1` | 2024-10-24 | Yes |
| Python | `mypy` | `1.13.0` | 2024-10-22 | Yes |
| Node / TS | `next` | `15.0.2` | 2024-10-24 | Yes |
| Node / TS | `react` | `18.3.1` | 2024-04-26 | Yes |
| Node / TS | `react-dom` | `18.3.1` | 2024-04-26 | Yes |
| Node / TS | `typescript` | `5.6.3` | 2024-10-08 | Yes |
| Node / TS | `tailwindcss` | `3.4.14` | 2024-10-15 | Yes |
| Node / TS | `@noble/ed25519` | `2.1.0` | 2024-02-19 | Yes |
| Node / TS | `@noble/hashes` | `1.5.0` | 2024-09-21 | Yes |
| Node / TS | `zod` | `3.23.8` | 2024-05-10 | Yes |
| Node / TS | `@tanstack/react-query` | `5.59.16` | 2024-10-22 | Yes |
| Node / TS | `motion` | `11.11.10` | 2024-10-23 | Yes |
| Node / TS | `recharts` | `2.13.0` | 2024-10-08 | Yes |
| Node / TS | `vitest` | `2.1.4` | 2024-10-24 | Yes |




---

## ADR-010: Database Role Least-Privilege and Engine-Level Append-Only Triggers

- **Date:** 2026-11-07
- **Context:** ProofRun requires the cryptographic system of record (run events, receipts, public ledger) to be physically immutable and append-only at the database engine level (FR-14, FR-16, FR-20). In addition, distinct database roles are required to partition application runtime operations from schema migrations and automated testing.
- **Decision:**
  1. **Three Dedicated Database Roles:**
     - `proofrun_migrator`: Full DDL privileges on schema `public` for Alembic migrations.
     - `proofrun_app`: Read/write access for operational tables, with `INSERT` and `SELECT` only on append-only tables (`run_events`, `ledger`, `receipts`).
     - `proofrun_test`: Dedicated test user with `CREATEDB` authority for throwaway integration test databases (`proofrun_test`).
  2. **Database Engine Triggers:** PL/pgSQL trigger function `enforce_append_only()` attached via `BEFORE UPDATE OR DELETE` triggers to `run_events`, `ledger`, and `receipts`. Any attempt to execute `UPDATE` or `DELETE` on these tables immediately raises an exception at the PostgreSQL engine level, guaranteeing immutability even if an application bug or compromised credential issues a mutation.
  3. **Zero Secrets in Repository:** Passwords are generated using `openssl rand -hex 24` on the control plane and stored in `/etc/proofrun/db.env` (mode 600, owned by `proofrun:proofrun`), never printed or committed to git.
