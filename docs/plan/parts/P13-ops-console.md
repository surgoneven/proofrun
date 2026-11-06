# P13 — Ops Console and Observability (Tier B)

**Goal:** Implement the token-protected operator console (`/ops`), live runner health telemetry, active run monitor, real-time LLM spend meter against the daily ceiling, and the global emergency kill switch toggle.

**Why it matters for judging:** Fulfills FR-32 and G5 (production feel). Gives operators immediate visibility into infrastructure health, queue latency, and exact token/compute costs.

**Dependencies:** P05 (guards and kill switch), P09 (API endpoints), P10 (web base).

---

## Files to Create

| Path | Purpose |
|---|---|
| `apps/api/proofrun_api/routers/ops.py` | Token-authenticated operations API endpoints |
| `apps/web/src/app/ops/page.tsx` | Ops Console dashboard page |
| `apps/web/src/components/ops/SpendMeter.tsx` | Visual progress meter for daily LLM spend vs \$10 cap |
| `apps/web/src/components/ops/KillSwitchControl.tsx` | Protected toggle with double-confirmation modal |
| `apps/web/src/components/ops/ActiveRunsTable.tsx` | Table of active runs, state, age, and policy |
| `tests/integration/test_p13_ops.py` | Security and authentication tests for ops routes |

---

## Ordered Atomic Tasks

1. Implement `routers/ops.py` with bearer token auth (`OPS_ADMIN_TOKEN`), returning system health, active jobs, spend summary, and kill switch toggle.
   **Commit:** `feat(p13): token-protected ops api endpoints`

2. Build `SpendMeter.tsx` showing current spend, daily ceiling, percentage bar, and token counts.
   **Commit:** `feat(p13): live llm spend meter component`

3. Build `KillSwitchControl.tsx` with confirmation modal preventing accidental triggering.
   **Commit:** `feat(p13): emergency kill switch ui control`

4. Build `ActiveRunsTable.tsx` showing live runs, durations, and cancel buttons.
   **Commit:** `feat(p13): active runs table and process monitor`

5. Assemble `/ops` page with auto-refresh every 5 seconds.
   **Commit:** `feat(p13): ops console dashboard layout`

6. Write and run tests verifying 401 Unauthorized without token and 200 OK with valid token.
   **Commit:** `feat(p13): ops console test suite green`

---

## Tests to Write First (`tests/integration/test_p13_ops.py`)

- `test_ops_endpoints_require_token()`: Asserts GET `/v1/ops/health` returns 401 when token header is omitted.
- `test_ops_kill_switch_toggle()`: Authenticated POST `/v1/ops/kill-switch` with `active=True` sets DB state and immediately blocks `/v1/runs`.
- `test_ops_spend_metrics_calculation()`: Validates that aggregated tokens and USD match sum of completed runs in `usage_meter`.

---

## Acceptance Criteria

```bash
pytest tests/integration/test_p13_ops.py -v
# Output: 4 passed in 0.52s

# Verify Ops endpoint with admin token:
curl -H "Authorization: Bearer test_admin_token" http://localhost:8000/v1/ops/health | jq '.status'
# "healthy"
```

---

## Human Actions Needed

None. Configured via `OPS_ADMIN_TOKEN` in `.env`.

---

## Negative Constraints

- **NEVER** expose the `/ops` endpoints or pages publicly without strict token validation.
- **NEVER** display full database connection strings or secret keys on the ops console.

---

## Common Mistakes

- Forgetting to require confirmation before toggling the kill switch.
- Excessive polling frequency overloading the PostgreSQL database.

---

## Commit List

1. `feat(p13): token-protected ops api endpoints`
2. `feat(p13): live llm spend meter component`
3. `feat(p13): emergency kill switch ui control`
4. `feat(p13): active runs table and process monitor`
5. `feat(p13): ops console dashboard layout`
6. `feat(p13): ops console test suite green`

---

## Done Report

```
Part: P13
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 4 passed, 0 failed
Ops Console: Live at /ops with token protection
Spend Meter: Real-time tracking against $10 daily ceiling
Kill Switch: Two-step confirmation active
Next part: P14
```
