# PROGRESS.md — ProofRun Development Progress

This file is the single source of truth for implementation status, verification evidence, and active tasks across ProofRun.

---

## 1. Overall Status

- **Phase:** Planning Complete / Ready for Execution
- **Current Milestone:** Tier A Execution Start
- **Target Deadline:** Nov 9, 2026, 05:00 BDT (~47 hours remaining)
- **Feature Freeze:** Nov 8, 2026, 15:15 BDT (T+35)
- **Demo Recording:** Nov 8, 2026, 21:15 BDT (T+41)

---

## 2. Parts Roadmap & Execution Status

| Part | Name | Tier | Status | Verification Evidence / Done Criteria |
|---|---|---|---|---|
| **P00** | Repo scaffold & tooling | A | **DONE (VERIFIED)** | `ruff check` & `mypy` clean, 4/4 pytest scaffold tests pass |
| **P01** | Two-VM infra bootstrap | A | **DONE (VERIFIED)** | Two-VM bootstrap green, Caddy HTTPS 200, Postgres healthy, gVisor verified, 11/11 tests pass |
| **P02** | Data layer (Postgres/Alembic) | A | **READY TO BUILD** | Alembic migration applied, append-only triggers verified |
| **P03** | Notary core & crypto | A | **READY TO BUILD** | RFC 8785 vectors pass, Ed25519 tamper tests pass |
| **P04** | Sandbox image & runner | A | **READY TO BUILD** | gVisor blocks network/filesystem, attestation verified |
| **P05** | Policy engine & guards | A | **READY TO BUILD** | Quotas enforced, budget ceiling halts requests |
| **P06** | LLM gateway (Vultr) | A | **READY TO BUILD** | Startup model probe green, structured repair verified |
| **P07** | Orchestrator & state machine | A | **READY TO BUILD** | 8 stages complete, self-healing retry & replay pass |
| **P08** | Evidence & safety analysis | A | **READY TO BUILD** | Claim checker catches false claims, injection detected |
| **P09** | API layer (REST + SSE) | A | **READY TO BUILD** | 28 endpoints active, SSE streams, work-package verified |
| **P10** | Web foundation & timeline | A | **READY TO BUILD** | Next.js 15 intake form and live SSE timeline render |
| **P11** | Receipt & verification UI | A | **READY TO BUILD** | In-browser signature verification green, forgery test works |
| **P12** | Red Team Lab & Blast Radius | A | **READY TO BUILD** | `make attack-suite` passes 15/15 blocked |
| **P13** | Ops console | B | **QUEUED (Tier B)** | Protected dashboard displays spend & kill switch |
| **P14** | Two-VM topology | B | **FOLDED (P01/P04)** | Day 1 Two-VM topology adopted; receipts record `tier: 2` |
| **P16** | Seeds & measured proof | A | **READY TO BUILD** | 7 anomalies seeded, `/proof` page numbers published |
| **P17** | Hardening & verification | A | **READY TO BUILD** | Gitleaks clean, Playwright E2E green, deploy gate active |
| **P18** | Docs & submission assets | A | **READY TO BUILD** | README with Vultr section, runbook, video recorded |

---

## 3. Server Environment Baseline (Probed T+0)

- **Host:** Vultr Cloud Compute (`64.177.12.214`)
- **OS:** Ubuntu 24.04.5 LTS (Noble Numbat), Linux kernel 6.8.0-147-generic
- **Compute:** 4 vCPU, 15.0 GiB RAM, 225 GB NVMe disk (204 GB available)
- **User:** `builder` (UID 1001, sudoer)
- **Python:** 3.12.3 installed system-wide
- **Git:** 2.43.0 installed
- **Missing components to install in P01:** Docker CE, gVisor (`runsc`), Node.js LTS, `proofrun` system user.

---

## 4. Execution History & Detailed Task Log

### Part P00 — Repo Scaffold & Tooling
- **Branch:** `part/p00-repo-scaffold` (merged to `main`)
- **Status:** Complete & Verified
- **Start Time:** 2026-11-07T15:45:05+06:00 (T+11h30m)
- **End Time:** 2026-11-07T15:56:00+06:00 (T+11h41m)
- **Duration:** 11 minutes

| Task | Description | Status | Commit | Timestamp (BDT) |
|---|---|---|---|---|
| Doc Sync | Apply approved patches from 06-DOC-ISSUES & model defaults | Done | `42017f8` | 15:44:44 |
| Task 1 | Monorepo directory structure & package stubs | Done | `d763bf3` | 15:45:34 |
| Task 2 | Root uv workspace & pyproject.toml definitions | Done | `8e82124` | 15:48:01 |
| Task 3 | Makefile with all standard entry points | Done | `e3b8430` | 15:48:37 |
| Task 4 | .env.example, LICENSE, SECURITY.md, .gitignore | Done | `a9ca30e` | 15:50:37 |
| Task 5 | ruff.toml & strict mypy.ini configuration | Done | `885a741` | 15:51:30 |
| Task 6 | Frontend Next.js & verifier-js package configurations | Done | `8fa8765` | 15:52:46 |
| Task 7 | GitHub Actions CI & scaffold test suite | Done | `382ac2a` | 15:54:50 |

**Verification Evidence:**
1. `ruff check .` -> `All checks passed!` (0 lint errors)
2. `mypy packages apps tests` -> `Success: no issues found in 9 source files` (strict mode clean)
3. `pytest tests/test_p00_scaffold.py -v` -> `4 passed in 0.15s`:
   - `test_makefile_has_required_targets`: PASSED
   - `test_env_example_matches_contract`: PASSED
   - `test_workspace_packages_exist`: PASSED
   - `test_gitignore_protects_secrets`: PASSED

---

### Part P01 — Two-VM Infrastructure Bootstrap
- **Branch:** `part/p01-infra-bootstrap`
- **Status:** Complete & Verified
- **Start Time:** 2026-11-07T16:31:50+06:00 (T+12h16m)
- **End Time:** 2026-11-07T18:15:00+06:00 (T+14h00m)
- **Duration:** 1h 43m (including SSH timeout and line-ending hardening)

| Task | Description | Status | Commit | Timestamp (BDT) |
|---|---|---|---|---|
| Step 0 | Amend plan for Two-VM topology from Day 1 (ADR-008) | Done | `896228d` | 16:30:37 |
| Task 1 | Control Plane setup script (Docker CE, Compose, proofrun user, UFW) | Done | `181f272` | 16:34:56 |
| Task 2 | Sandbox Host setup script (Docker CE, gVisor runsc, runner user, port 8080 isolation) | Done | `4035d94` | 16:36:29 |
| Task 3 | Interactive secret injection script `set-secret.sh` (hidden input, mode 600) | Done | `d2bf162` | 16:36:58 |
| Task 4 | Docker Compose stack & Caddyfile with automated HTTPS on `64-177-12-214.sslip.io` | Done | `64a9d1e` | 16:40:48 |
| Line Endings | Add `.gitattributes` forcing LF and normalize repository line endings | Done | `9345a26` | 17:24:36 |
| Task 5 | SSH hardening on both hosts (disable passwords, key-only auth, tested in 2nd session) | Done | `b3725b0` | 17:41:33 |
| Task 6 | Operational management scripts (`deploy.sh`, `rollback.sh`, `cost-report.sh`, `health-check.sh`), runbook, makefile | Done | `a525e51` | 18:13:08 |
| Task 7 | Two-VM remote infrastructure automated test suite (`tests/test_p01_infra.py`) | Done | `9f3c7a9` | 18:14:02 |

**Verification Evidence:**
1. `pytest tests/test_p01_infra.py -v` -> `11 passed in 45.10s`:
   - `test_control_plane_docker_and_compose`: PASSED (Docker 29.9.3, Compose v5.7.0)
   - `test_control_plane_proofrun_user_and_permissions`: PASSED (`proofrun` UID 999, `/etc/proofrun` mode 700)
   - `test_control_plane_https_smoke_endpoint`: PASSED (`https://64-177-12-214.sslip.io/healthz` returns 200 JSON with Let's Encrypt TLS)
   - `test_control_plane_postgres_internal_health`: PASSED (`pg_isready` accepting connections)
   - `test_control_plane_postgres_not_exposed_publicly`: PASSED (Port 5432 bound to `127.0.0.1`, blocked from public internet)
   - `test_sandbox_host_docker_and_gvisor_runtime`: PASSED (Docker 29.9.3, `runsc` version `release-20261102.0`)
   - `test_sandbox_host_gvisor_execution`: PASSED (`docker run --rm --runtime=runsc hello-world` verified)
   - `test_sandbox_host_runner_user`: PASSED (`runner` UID 999 exists)
   - `test_sandbox_host_port_isolation`: PASSED (Port 8080 unreachable from public internet, allowed ONLY from `64.177.12.214`)
   - `test_ssh_hardening_both_hosts[64.177.12.214]`: PASSED (`passwordauthentication no`, `pubkeyauthentication yes`)
   - `test_ssh_hardening_both_hosts[45.76.31.120]`: PASSED (`passwordauthentication no`, `pubkeyauthentication yes`)
2. `pytest tests/test_p00_scaffold.py -v` -> `4 passed in 0.09s` (zero regressions)
3. `ruff check .` -> `All checks passed!`
4. `mypy tests/test_p01_infra.py` -> `Success: no issues found in 1 source file`

---

## 5. Part P02 — Data Layer (PostgreSQL & Alembic)

- **Status:** COMPLETED
- **Branch:** `part/p02-data-layer`
- **Execution Clock:**
  - Start: 2026-11-07 18:55 BDT (UTC+6)
  - End: 2026-11-07 19:30 BDT (UTC+6)
- **Delivered Files:**
  - `packages/core/proofrun_core/enums.py`: Domain enums (`RunState`, `EventKind`, `PolicyPreset`, `Verdict`, `JobStatus`, `ArtifactClass`, etc.)
  - `packages/core/proofrun_core/models.py`: SQLAlchemy 2.0 mapped models for all 15 tables with timezone-aware UTC timestamps and constraints
  - `packages/core/proofrun_core/db.py`: Async engine factory, sessionmaker, and URL normalization (`asyncpg`)
  - `packages/core/proofrun_core/repositories.py`: Typed async repositories for runs, events, attempts, receipts, jobs, ledger, artifacts, and retention
  - `packages/core/alembic.ini`: Alembic migration configuration
  - `packages/core/migrations/env.py`: Async migration environment
  - `packages/core/migrations/script.py.mako`: Migration template
  - `packages/core/migrations/versions/0001_initial_schema.py`: Initial migration with 15 tables, policy presets/kill switch seeds, and `enforce_append_only()` triggers
  - `packages/core/proofrun_core/py.typed`: PEP 561 typing marker
  - `infra/scripts/init-db-roles.sh`: Server-side initialization of `proofrun_migrator`, `proofrun_app`, and `proofrun_test` roles with mode 600 `/etc/proofrun/db.env`
  - `infra/scripts/run-tests-remote.sh`: Remote test runner wrapper executing migrations and pytest inside the control plane
  - `tests/integration/test_p02_data_layer.py`: Comprehensive test suite verifying CRUD, hash chaining, triggers, SKIP LOCKED queue, and retention
- **Commits:**
  1. `3b61a74`: `feat(p02): domain enums and state definitions`
  2. `6d5e41b`: `feat(p02): sqlalchemy async orm models`
  3. `1335ca0`: `feat(p02): initial alembic migration with immutable triggers`
  4. `ee35228`: `feat(p02): async database repositories`
  5. `6c77275`: `feat(p02): database layer integration tests green`
- **Verification Evidence:**
  1. **Remote Integration Tests:** `tests/integration/test_p02_data_layer.py` executed on control plane (`64.177.12.214`):
     - `test_create_session_and_run`: PASSED
     - `test_append_event_chain_success`: PASSED (3 events hash-chained with sequence ordering)
     - `test_run_events_append_only_trigger`: PASSED (UPDATE/DELETE blocked by `enforce_append_only()` trigger)
     - `test_job_queue_skip_locked`: PASSED (Two concurrent workers claimed distinct jobs atomically)
     - `test_ledger_append_only_trigger`: PASSED (UPDATE/DELETE blocked on ledger)
     - `test_receipts_append_only_trigger`: PASSED (UPDATE/DELETE blocked on receipts)
     - `test_retention_job_deletes_artifacts_not_receipts`: PASSED (Expired artifacts deleted; receipts and ledger preserved)
     - `test_migration_upgrade_downgrade`: PASSED (Alembic downgrade base and upgrade head cleanly executed)
     - Result: **8 passed in 0.58s**
  2. **Local Regression Suite:** `pytest tests/test_p00_scaffold.py tests/test_p01_infra.py -v`:
     - **15 passed in 54.26s** (zero regressions across P00 scaffold and P01 two-VM infra checks)
  3. **Lint & Formatting:** `ruff check .` -> `All checks passed!`, `ruff format --check .` -> `19 files already formatted`
  4. **Type Checking:** `mypy` on `packages/core/proofrun_core` and `tests/integration/test_p02_data_layer.py` -> `Success: no issues found`

---

## 6. Immediate Next Step

Begin implementation of **Part P03 (Cryptographic Notary & Verifier Core)**:
- Generate and manage Ed25519 notary keypair on the control plane.
- Implement RFC 8785 JSON canonicalization algorithm (`packages/notary/canonical.py`).
- Implement receipt sealing and verification (`packages/notary/signer.py`, `packages/notary/verifier.py`).
- Implement TypeScript browser verification package (`packages/verifier-js`).

