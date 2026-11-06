# P00 — Repo Scaffold and Tooling

**Goal:** Create the monorepo structure, Makefile, linting, typing, testing configs, CI workflow, `.env.example`, LICENSE, SECURITY.md, and `.geminiignore`, and validate that all local and server development tooling works.

**Why it matters for judging:** Provides reproducible build engineering (G5), eliminates environment drift, and guarantees automated lint, type check, and test verification across all subsequent parts.

**Dependencies:** None.

---

## Files to Create

| Path | Purpose |
|---|---|
| `Makefile` | Canonical automation entry points for all development and operations |
| `.env.example` | Template for all environment variables with non-secret defaults |
| `LICENSE` | MIT License (2026, ProofRun Contributors) |
| `SECURITY.md` | Responsible disclosure policy and trust zone security boundaries |
| `.gitignore` | Ignores `.venv`, `__pycache__`, `.env`, keys, node_modules, build outputs |
| `.geminiignore` | Ignores large binary and build trees for AI tool context efficiency |
| `pyproject.toml` | Root uv workspace configuration |
| `apps/api/pyproject.toml` | FastAPI control plane service dependencies |
| `apps/worker/pyproject.toml` | Orchestrator background worker dependencies |
| `packages/core/pyproject.toml` | Shared domain models, enums, state machine, and guards |
| `packages/notary/pyproject.toml` | RFC 8785 canonical JSON, hashing, and Ed25519 signing |
| `packages/claims/pyproject.toml` | Evidence checker, prose scanner, injection scanner, AST pre-flight |
| `packages/llm_gateway/pyproject.toml` | Vultr Serverless Inference gateway and prompt registry |
| `packages/runner_client/pyproject.toml` | Typed HTTP client for runner daemon |
| `packages/verifier_js/package.json` | Browser verification package (TypeScript) |
| `apps/web/package.json` | Next.js 15 App Router web application |
| `ruff.toml` | Python linter and formatter configuration |
| `mypy.ini` | Python strict static type checker configuration |
| `apps/web/tsconfig.json` | TypeScript strict configuration for frontend |
| `apps/web/tailwind.config.ts` | Tailwind CSS configuration with design tokens |
| `.github/workflows/ci.yml` | GitHub Actions workflow for lint, typecheck, and test |
| `tests/test_p00_scaffold.py` | Scaffold integrity test suite |

---

## Ordered Atomic Tasks

1. Create directory structure for all apps, packages, services, infra, seeds, and tests.
   **Commit:** `feat(p00): monorepo directory structure`

2. Write root `pyproject.toml` configuring uv workspace and write individual `pyproject.toml` files for all Python modules.
   **Commit:** `feat(p00): uv workspace and python project definitions`

3. Write `Makefile` with targets: `setup`, `dev`, `test`, `lint`, `typecheck`, `attack-suite`, `seed`, `deploy`, `rollback`, `cost-report`, `teardown`.
   **Commit:** `feat(p00): makefile with standard targets`

4. Write `.env.example`, `LICENSE`, `SECURITY.md`, `.gitignore`, and `.geminiignore`.
   **Commit:** `feat(p00): environment templates and project governance docs`

5. Write `ruff.toml` and `mypy.ini`.
   **Commit:** `feat(p00): python linting and strict typecheck configuration`

6. Write frontend configuration: `apps/web/package.json`, `tsconfig.json`, `tailwind.config.ts`, `vitest.config.ts`.
   **Commit:** `feat(p00): frontend package configuration and tooling`

7. Write `.github/workflows/ci.yml` and scaffold test `tests/test_p00_scaffold.py`.
   **Commit:** `feat(p00): github actions ci and scaffold verification test`

---

## Tests to Write First (`tests/test_p00_scaffold.py`)

- `test_makefile_has_required_targets()`: Reads `Makefile` and asserts presence of: `setup`, `test`, `lint`, `typecheck`, `attack-suite`, `deploy`, `rollback`, `teardown`.
- `test_env_example_matches_contract()`: Verifies that every environment variable specified in `01-CONTRACTS.md §8` exists in `.env.example`.
- `test_workspace_packages_exist()`: Verifies directories and `pyproject.toml` exist for all uv workspace packages.
- `test_gitignore_protects_secrets()`: Asserts `.env`, `*.pem`, `*.key`, and `keys/` are excluded.

---

## Acceptance Criteria

```powershell
# 1. Python lint clean
ruff check .

# 2. Python types clean
mypy packages apps

# 3. Scaffold tests pass
pytest tests/test_p00_scaffold.py -v
# Output: 4 passed in 0.25s
```

---

## Human Actions Needed

None. Local file creation and configuration only.

---

## Negative Constraints

- **DO NOT** install packages without lockfile pinning.
- **DO NOT** use floating versions or `latest`.
- **DO NOT** place secrets or real credentials in `.env.example`.
- **DO NOT** use PowerShell invalid operators like `&&` in local scripts; use `;` or separate lines.

---

## Common Mistakes

- Writing Unix-only commands in the local Windows Makefile without PowerShell equivalents or cross-platform wrappers.
- Forgetting member package declarations in root `pyproject.toml`.
- Leaving out required env vars from `01-CONTRACTS.md §8`.

---

## Commit List

1. `feat(p00): monorepo directory structure`
2. `feat(p00): uv workspace and python project definitions`
3. `feat(p00): makefile with standard targets`
4. `feat(p00): environment templates and project governance docs`
5. `feat(p00): python linting and strict typecheck configuration`
6. `feat(p00): frontend package configuration and tooling`
7. `feat(p00): github actions ci and scaffold verification test`

---

## Done Report

```
Part: P00
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 4 passed, 0 failed
make lint: clean
make typecheck: clean
Acceptance output: all scaffold validation tests passed
Known gaps: None
Next part: P01
```
