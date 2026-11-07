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

## ADR-003: Single-Host (Tier 1) Bootstrap with Two-VM (Tier 2) Upgrade Path

- **Date:** 2026-11-07
- **Context:** Submissions close in 48 hours. Establishing a 2-VM private VPC topology immediately introduces networking and provisioning points of failure before the core product can run.
- **Decision:** Build and verify the entire system in Single-Host Mode on VM-A first (Tier 1), where the runner runs locally bound to `127.0.0.1`. Upgrade to Two-VM mode (Tier 2 / P14) once Tier A is green.
- **Why:** Protects the critical path. The Work Receipt explicitly records `tier: 1` vs `tier: 2`, ensuring mathematical and architectural honesty at all times.
- **Consequences:** P14 is placed in Tier B.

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

- **Date:** 2026-11-07
- **Context:** Operator decision on physical infrastructure topology and security separation.
- **Decision:** Docker and gVisor are installed ONLY on a second Vultr server named proofrun-sandbox (Chicago, Ubuntu 24.04, builder user, public IP 45.76.31.120, reachable only from the control-plane server through a Vultr firewall group, plus HMAC-signed requests). The control-plane server (64.177.12.214) runs Caddy, Postgres, api, worker and web and never runs untrusted code. No VPC. Receipts record tier=2. P14 is folded into P01 and P04. P01 and P04 will be updated in the next prompt.
- **Why:** Physical separation ensures the control plane holds all credentials (database, notary keys, Vultr API keys) and never executes untrusted code, while the sandbox host holds zero secrets and executes all user and agent-generated scripts inside gVisor containers.
- **Consequences:** The runner daemon on 45.76.31.120 requires HMAC request authentication and Vultr firewall restriction allowing access solely from 64.177.12.214.

