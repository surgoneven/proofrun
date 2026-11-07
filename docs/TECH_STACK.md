# TECH_STACK — ProofRun

Strict dependency manifest. Anything not listed needs a `DECISIONS.md` entry before use (AGENTS.md §5).

## 1. Version policy (read first)

- Targets below are **major-version intents**, not exact pins. At install time the agent must **check the official registry**, choose the current stable release compatible with the rest of the stack, and **pin exact versions** in lockfiles (`uv.lock`, `package-lock.json`/`pnpm-lock.yaml`).
- Never use `latest`, ranges that float majors, or any release published in the **last 14 days**.
- Record every resolved version in `docs/DECISIONS.md` (one table) after the first install of each package group.
- Run dependency audit tools (`pip-audit`, `npm audit` or equivalents) at each part's completion; resolve or document findings.
- Linux target: Ubuntu LTS on Vultr. Developer machine: whatever the operator uses; all work must also run through the Makefile in Docker where practical.

## 2. Platform and infrastructure (Vultr)

| Concern | Choice | Notes |
|---|---|---|
| Compute | Vultr Cloud Compute, **Dedicated CPU (VX1)**, hourly billing | VM-A (build server + control plane): about 4 vCPU / 16 GB with local NVMe. VM-B (sandbox host, created later): about 2 vCPU / 8 GB. Ubuntu 24.04 LTS. Never GPU or bare metal |
| Region | One US region where the plan is available; both VMs in the same region | Prefer closeness to the Salt Lake City judges (e.g., Seattle) over the operator's location |
| Network | Vultr VPC (private network) + Vultr Firewall groups | Runner reachable only from VM-A private IP |
| LLM | **Vultr Serverless Inference**, OpenAI-compatible, `https://api.vultrinference.com/v1` | Required for all agent LLM calls. Models chosen at runtime from the live list |
| Optional | Vultr API (Tier 3 instances, inventory, cleanup) | Key only on VM-A; account API access + IP allow-list required |
| Optional | Vultr Object Storage (S3-compatible) | Behind `ArtifactStore` interface; not required for core |
| Not used | Vultr GPUs | Unavailable for this event |
| Not used | Kubernetes, managed brokers | Complexity not justified |
| OS | Ubuntu LTS | Both VMs |

## 3. Backend (control plane)

| Layer | Choice | Why |
|---|---|---|
| Language | **Python 3.12+** | Fast iteration, strong typing tooling, best fit for data/LLM/crypto work |
| Web framework | **FastAPI** + **Uvicorn** (ASGI) | Typed, async, auto OpenAPI, SSE-friendly |
| Validation/config | **Pydantic v2** + **pydantic-settings** | Boundary validation, env config fail-fast |
| ORM / DB access | **SQLAlchemy 2.x (async)** + **asyncpg**; **Alembic** migrations | Mature, typed, reversible migrations |
| Database | **PostgreSQL 16+** (container on VM-A) | Queue via `SKIP LOCKED`, JSONB, constraints, append-only enforcement |
| Queue | Postgres-backed jobs table | No broker to operate |
| HTTP client | **httpx** | Runner client, health probes |
| LLM client | **openai** Python SDK (configured for Vultr base URL) | OpenAI-compatible; used only inside `llm_gateway` |
| Crypto | **cryptography** (Ed25519, SHA-256) | Audited library; no custom crypto |
| Canonical JSON | Small in-repo RFC 8785-style implementation with test vectors, or a vetted library chosen via DECISIONS | Must be byte-stable across Python and TypeScript |
| Data profiling | **pandas**, **openpyxl** (read-only, no formula evaluation), **numpy** | Used by control plane **only for profiling trusted-parsed metadata**; parsing runs defensively with size limits |
| Static analysis | Python `ast` (stdlib) | Pre-flight analyzer |
| Logging | **structlog** (JSON) | Structured logs with request/run IDs |
| Rate limiting | In-app limiter backed by Postgres counters | No Redis |
| Testing | **pytest**, **pytest-asyncio**, **hypothesis** (crypto/canonicalization), **respx** (HTTP mocks), **testcontainers** or Compose-based Postgres | Property tests for hashing and tamper cases |
| Lint/format/types | **ruff**, **mypy --strict** | Enforced in CI and Makefile |
| Package/env manager | **uv** | Fast, lockfile-based |
| Security checks | **bandit**, **pip-audit**, **gitleaks** (or equivalent secret scanner) | Run before commits/deploys |

## 4. Runner and sandbox

| Layer | Choice | Notes |
|---|---|---|
| Runner language | Python 3.12 (FastAPI or minimal ASGI app) | Narrow API (ARCHITECTURE §7) |
| Container engine | **Docker Engine** (Docker is the organizers' recommended approach) | Used via Docker SDK for Python on VM-B only |
| Isolation runtime | **gVisor (`runsc`)** registered as a Docker runtime | Preferred; hardened default runtime + seccomp as loud fallback |
| Sandbox image | Slim Python base, **pinned** libs: pandas, numpy, scipy (if needed), matplotlib, openpyxl, pyarrow optional, standard library | Built reproducibly; referenced by **digest**; no pip/network at runtime |
| Process supervision | **systemd** unit for runner, janitor timer | Restart on failure |
| Attestation | Ed25519 via **cryptography** | Separate executor key |
| Alternatives considered | Microsandbox, OpenSandbox, E2B, Firecracker | Documented in DECISIONS; Docker+gVisor chosen for reliability and automation by an AI builder |

## 5. Frontend

| Layer | Choice | Why |
|---|---|---|
| Framework | **Next.js (current stable, App Router)** + **React** + **TypeScript (strict)** | SSR for shareable receipt pages, strong ecosystem |
| Styling | **Tailwind CSS** with in-repo **design tokens** (CSS variables) | Fast, consistent, themeable |
| Components | **Radix UI primitives** (headless) and in-repo components; shadcn-style patterns allowed | Accessible by default; distinctive look via our own tokens |
| Motion | **Motion** (Framer Motion successor) for purposeful animation, CSS transitions otherwise | Blast Radius and timeline animations |
| Data fetching | Native `fetch` + **TanStack Query** | Caching, retries |
| Realtime | Native `EventSource` (SSE) with resume | No WebSocket server |
| Validation | **Zod** | Mirrors API schemas |
| Verification | **@noble/ed25519** and **@noble/hashes** (audited) or WebCrypto Ed25519 where available | Browser-side signature and hash checks |
| Charts | **Recharts** or lightweight SVG components | Resource meters, scorecards |
| Fonts | Self-hosted, with fallbacks; distinctive display + mono pairing chosen in design tokens | No third-party font requests required |
| Testing | **Vitest**, **Testing Library**, **Playwright** (E2E and screenshot capture for submission assets) | |
| Lint/format | **ESLint**, **Prettier**, `tsc --noEmit` | |
| Package manager | **pnpm** or npm with lockfile (pick one in DECISIONS) | |
| Runtime | **Node.js LTS** | Next.js with `output: "standalone"` in `next.config.ts` for lean Docker images |

## 6. Edge, deployment, CI

| Concern | Choice |
|---|---|
| Reverse proxy / TLS | **Caddy** (automatic HTTPS, security headers, body size limits) |
| Orchestration on host | **Docker Compose** (one stack per VM; runner on VM-B as systemd service) |
| Images | Multi-stage Dockerfiles, non-root users, pinned base image digests, minimal layers |
| CI | **GitHub Actions**: lint, types, unit/integration tests, build, secret scan, dependency audit |
| Deploy | Scripted from repo (`make deploy`): pull, build, migrate, restart, health-check, attack-suite gate; rollback to previous tag |
| Provisioning | Idempotent shell scripts in `infra/` (no Terraform required); Vultr Console steps given as HUMAN ACTION blocks |
| Backups | Scheduled `pg_dump` + volume snapshot procedure |
| Diagrams | **Mermaid** in docs |
| Domain | A real hostname for HTTPS (operator-provided via HUMAN ACTION) |

## 7. Development environment and agent tooling

- **Antigravity App** on the operator's Windows PC is the primary builder, opened on a local clone of the repo so `AGENTS.md` loads. It reaches the Vultr build server (VM-A) through plain SSH commands (Windows OpenSSH, key already installed) and never depends on any built-in remote feature. The Antigravity CLI (`agy`) on the server is optional; if used, it authenticates with the CLI's manual URL-and-code flow inside **tmux**.
- **Server tooling:** `git`, **GitHub CLI (`gh`)** for AI-managed GitHub work (authentication via a HUMAN ACTION block), `tmux`, `make`, `uv`, Node LTS, Docker, `ufw`/Vultr Firewall.
- **Playwright MCP** (dev-time only) for the builder to see and test the running app in a real browser; never in the product runtime. Subagents are used for isolated tasks (research, test writing, diff review). Each MCP server still needs a DECISIONS entry.
- Optional MCP servers only if they add value (e.g., documentation lookup); each requires a DECISIONS entry. No MCP server may receive secrets from the sandbox or the production `.env`.
- Make targets are the only supported entry points: `make setup`, `make dev`, `make test`, `make lint`, `make typecheck`, `make attack-suite`, `make seed`, `make deploy`, `make rollback`, `make cost-report`, `make teardown`.

## 8. Environment variables (documented in `.env.example`, validated at startup)

**Control plane (VM-A)**
- `APP_ENV`, `APP_BASE_URL`, `LOG_LEVEL`
- `DATABASE_URL` (default: `postgresql+asyncpg://proofrun:CHANGE_ME_PASSWORD@localhost:5432/proofrun`)
- `VULTR_INFERENCE_BASE_URL` (default `https://api.vultrinference.com/v1`), `VULTR_INFERENCE_API_KEY`
- `LLM_PLANNER_MODEL` (default: `glm-5.3`), `LLM_PLANNER_FALLBACK` (default: `qwen3.8-27b`), `LLM_EXPLAINER_MODEL` (default: `deepseek-v4.1-flash-1017`), `LLM_EXPLAINER_FALLBACK` (default: `glm-5.3-flash`). Note: P06 will run a bake-off among `glm-5.3`, `glm-5.2`, `qwen3.8-27b`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-pro`, and `minimax-m3.1-flash` and finalize by measured results.
- `LLM_DAILY_USD_CEILING`, `LLM_RUN_TOKEN_CAP`
- `NOTARY_KEY_PATH`, `NOTARY_KEY_ID`
- `RUNNER_URL`, `RUNNER_HMAC_SECRET`, `RUNNER_EXECUTOR_PUBKEY` (or retrieval at startup with pinning)
- `VULTR_API_KEY`, `VULTR_REGION`, `VULTR_SANDBOX_SNAPSHOT_ID`, `TIER3_ENABLED`, `TIER3_MAX_CONCURRENT`, `TIER3_TTL_MINUTES`
- `OPS_ADMIN_TOKEN`
- `ARTIFACT_STORE` (`local`|`s3`), `ARTIFACT_ROOT`, optional S3 settings
- `QUOTA_RUNS_PER_HOUR`, `QUOTA_MAX_UPLOAD_MB`, `QUOTA_GLOBAL_CONCURRENCY`, `RETENTION_DAYS`

**Runner (VM-B / ephemeral)**
- `RUNNER_BIND_ADDR` (private interface), `RUNNER_HMAC_SECRET`, `EXECUTOR_KEY_PATH`
- `SANDBOX_IMAGE_DIGEST`, `SANDBOX_RUNTIME` (`runsc`|`runc-hardened`)
- `MAX_*` clamp values (memory, CPU, pids, wall clock, output bytes, artifacts count)

Rules: secrets only in server-side env files (mode 600) outside the repo; frontend gets only non-secret public config; the sandbox receives none of these.

## 9. Explicitly excluded (and why)

| Excluded | Reason |
|---|---|
| Any non-Vultr LLM provider at runtime | Challenge rule |
| Kubernetes / service mesh | Overkill for scope; hurts reliability of an AI-driven build |
| Redis / Kafka / RabbitMQ | Postgres queue suffices |
| LangChain / agent frameworks | Hidden behavior, harder to audit; our orchestrator is explicit and recorded |
| Native tool/function-calling dependence | Not reliably available across Vultr models |
| Browser automation (Playwright in sandbox) | Pattern B out of scope; Playwright is used only for our own UI tests |
| Package installation inside sandboxes | Breaks containment and determinism |
| localStorage-based secrets, third-party trackers | Privacy/security |
| Heavy auth providers | Anonymous sessions + API keys are enough for this scope |

## 10. Verification checklist before first install

The agent must, and report results:
1. Check Python, Node, Docker, and gVisor current stable versions from official sources; confirm compatibility; apply the 14-day rule.
2. Confirm Vultr Serverless Inference reachable and list available models; report which are suitable for code generation and explanation; confirm whether JSON-mode style outputs behave reliably with a small probe (no secrets in logs).
3. Confirm the Antigravity CLI is launched from repo root and loads `AGENTS.md`.
4. Confirm `runsc` can be registered with Docker on the target Vultr VM class; if not, document the fallback and its recorded degradation.
