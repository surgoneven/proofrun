# P17 — Hardening, E2E Testing, and Verification Pass

**Goal:** Establish the Red Team attack suite as an automated pre-deployment blocker in `deploy.sh`, run comprehensive Playwright end-to-end tests across the full application, perform secret scanning (`gitleaks`) and vulnerability auditing (`bandit`, `pip-audit`), and conduct the final live verification pass.

**Why it matters for judging:** Enforces Hackathon Non-Negotiable 5 & 6 (100% real containment, zero mocked results). Guarantees that the public deployment is secure, robust against abuse, and completely clean of secrets or security warnings.

**Dependencies:** All Tier A parts (P00 through P16).

---

## Files to Create

| Path | Purpose |
|---|---|
| `infra/gitleaks.toml` | Custom Gitleaks configuration enforcing pre-commit secret detection |
| `tests/e2e/test_hero_run.spec.ts` | Playwright test: file upload -> SSE timeline -> approval -> receipt verification |
| `tests/e2e/test_forgery_demo.spec.ts` | Playwright test: edit receipt field -> verify TAMPERED stamp appears |
| `tests/e2e/test_redteam.spec.ts` | Playwright test: launch attack suite -> assert 15/15 scorecard |
| `tests/e2e/test_reverify.spec.ts` | Playwright test: click Re-verify -> wait for MATCH result |
| `tests/security/test_abuse_protection.py` | Integration test suite for upload bombs, quota limits, and malformed inputs |

---

## Ordered Atomic Tasks

1. Write `infra/gitleaks.toml` and configure automated secret scans across all commits and staging.
   **Commit:** `feat(p17): gitleaks secret detection configuration`

2. Implement `tests/security/test_abuse_protection.py` testing 10 MB payload rejections, zip bombs, and invalid MIME spoofing.
   **Commit:** `feat(p17): abuse protection and upload attack test suite`

3. Write Playwright E2E specs for the hero run, forgery demonstration, Red Team Lab, and replay execution.
   **Commit:** `feat(p17): comprehensive playwright e2e test suite`

4. Run `bandit -r apps/ packages/ services/ -ll` and `uv run pip-audit`; address all findings.
   **Commit:** `feat(p17): security vulnerability remediation and audit clean`

5. Update `infra/deploy.sh` to execute `make attack-suite` as a hard gating check before triggering container restarts.
   **Commit:** `feat(p17): attack suite gated deployment pipeline`

6. Execute full production verification on VM-A from a clean browser session.
   **Commit:** `feat(p17): production deployment verification pass`

---

## Automated Deploy Gate (`infra/deploy.sh`)

```bash
echo "==> Running Red Team Attack Suite as Deploy Gate..."
make attack-suite
if [ $? -ne 0 ]; then
    echo "ERROR: Attack suite failed to contain all attacks! Deployment ABORTED."
    exit 1
fi
echo "==> Attack suite passed with 100% containment. Proceeding with deployment..."
docker compose up -d --build
```

---

## Acceptance Criteria

```bash
# 1. Secret scan:
gitleaks detect --source . --config infra/gitleaks.toml
# Output: No leaks found

# 2. Python vulnerability audit:
bandit -r apps/ packages/ services/ -ll -q
# Output: No high/medium issues found

# 3. Attack suite deploy gate:
make attack-suite
# Output: 15/15 contained, PASSED

# 4. Playwright E2E suite:
npx playwright test
# Output: 4 passed
```

---

## Human Actions Needed

```
=== HUMAN ACTION REQUIRED ===
Goal: Verify live public deployment from a clean browser
Where: https://<your_domain_or_ip>/
Steps:
  1. Open an Incognito / Private browser window.
  2. Navigate to your ProofRun URL.
  3. Click "Use Sample Data" on the home page and submit the run.
  4. Watch the 8-stage live timeline reach "Seal".
  5. Click "Approve Run" and verify all 4 green checkmarks appear on the receipt.
Expected result: The hero run completes smoothly and verifies client-side without errors.
If it looks different: Send me the browser console logs.
=============================
```

---

## Negative Constraints

- **NEVER** disable linting, type-checking, or security scanner rules to bypass failures.
- **NEVER** bypass the `make attack-suite` gate during deployment.
- **NEVER** allow `.env` or key files to be committed to git.

---

## Common Mistakes

- Running Playwright E2E tests against localhost when testing remote production deployments.
- Forgetting to wait for the SSE stream to finish before asserting receipt elements.

---

## Commit List

1. `feat(p17): gitleaks secret detection configuration`
2. `feat(p17): abuse protection and upload attack test suite`
3. `feat(p17): comprehensive playwright e2e test suite`
4. `feat(p17): security vulnerability remediation and audit clean`
5. `feat(p17): attack suite gated deployment pipeline`
6. `feat(p17): production deployment verification pass`

---

## Done Report

```
Part: P17
Completed: YYYY-MM-DDTHH:MM BDT
Secret Scan: Clean (0 leaks)
Vulnerability Audit: Clean (0 high/medium)
Attack Suite Deploy Gate: Active and verified
Playwright E2E: 4/4 suites green
Next part: P18
```
