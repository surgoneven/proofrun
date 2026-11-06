# P05 — Policy Engine, Quotas, and Budget Guards

**Goal:** Implement predefined policy presets (Standard, Strict, Maximum), IP and session rate-limiting quotas, global concurrency control, daily LLM budget guards, and an emergency admin kill switch.

**Why it matters for judging:** Protects the platform against denial-of-service and runaway spend (FR-23, FR-30, FR-33), ensuring the \$200 hackathon credit is safeguarded and the public demo remains stable throughout evaluation.

**Dependencies:** P02 (PostgreSQL usage and quota counters).

---

## Files to Create

| Path | Purpose |
|---|---|
| `packages/core/proofrun_core/policy.py` | Policy presets with concrete resource numbers (`01-CONTRACTS.md §4`) |
| `packages/core/proofrun_core/guards.py` | QuotaGuard, BudgetGuard, and KillSwitchGuard implementations |
| `packages/core/proofrun_core/quota_counters.py` | PostgreSQL-backed atomic rate limit and concurrency counters |
| `apps/api/proofrun_api/middleware/guards.py` | FastAPI request interception middleware |
| `tests/unit/test_p05_policy.py` | Preset values, clamping, and guard unit tests |
| `tests/integration/test_p05_guards.py` | Multi-session concurrency and quota exhaustion tests |

---

## Ordered Atomic Tasks

1. Define policy presets dictionary with exact parameters matching `01-CONTRACTS.md §4`.
   **Commit:** `feat(p05): concrete policy presets definition`

2. Implement `quota_counters.py` with PostgreSQL atomic increment and window expiration queries.
   **Commit:** `feat(p05): postgres-backed atomic quota counters`

3. Implement `BudgetGuard` tracking daily USD spend against `$10.00` ceiling and per-run 16,000 token caps.
   **Commit:** `feat(p05): llm budget and token ceiling guards`

4. Implement `KillSwitchGuard` reading atomic state from `kill_switch` database table.
   **Commit:** `feat(p05): platform emergency kill switch guard`

5. Implement FastAPI middleware intercepting `POST /v1/runs` and `POST /v1/work-packages`.
   **Commit:** `feat(p05): api guard enforcement middleware`

6. Write and run tests verifying 429 and 503 responses when limits are reached.
   **Commit:** `feat(p05): policy and guard test suite green`

---

## Concrete Preset Definitions (`policy.py`)

```python
POLICY_PRESETS: dict[str, dict[str, Any]] = {
    "Standard": {
        "memory_mb": 256,
        "cpu_quota_percent": 25,
        "pids_limit": 32,
        "wall_clock_seconds": 45,
        "output_bytes_cap": 5 * 1024 * 1024,      # 5 MB
        "artifact_count_max": 10,
        "max_attempts": 3,
        "stdout_bytes_cap": 64 * 1024,            # 64 KB
        "stderr_bytes_cap": 64 * 1024,            # 64 KB
        "tmpfs_mb": 50,
        "require_no_unverified_claims": False,
        "high_severity_preflight_blocks": False,
        "tier": 1,
    },
    "Strict": {
        "memory_mb": 128,
        "cpu_quota_percent": 15,
        "pids_limit": 16,
        "wall_clock_seconds": 30,
        "output_bytes_cap": 2 * 1024 * 1024,      # 2 MB
        "artifact_count_max": 5,
        "max_attempts": 2,
        "stdout_bytes_cap": 32 * 1024,
        "stderr_bytes_cap": 32 * 1024,
        "tmpfs_mb": 25,
        "require_no_unverified_claims": True,
        "high_severity_preflight_blocks": True,
        "tier": 1,
    },
    "Maximum": {
        "memory_mb": 512,
        "cpu_quota_percent": 50,
        "pids_limit": 64,
        "wall_clock_seconds": 90,
        "output_bytes_cap": 10 * 1024 * 1024,
        "artifact_count_max": 20,
        "max_attempts": 3,
        "stdout_bytes_cap": 128 * 1024,
        "stderr_bytes_cap": 128 * 1024,
        "tmpfs_mb": 100,
        "require_no_unverified_claims": True,
        "high_severity_preflight_blocks": True,
        "tier": 3,
    },
}
```

---

## Tests to Write First (`tests/unit/test_p05_policy.py`)

- `test_policy_preset_exact_values()`: Asserts each parameter in `POLICY_PRESETS` matches specification.
- `test_session_quota_exhaustion()`: Generates 5 runs for a single session; 6th run raises `QuotaExceededError`.
- `test_global_concurrency_ceiling()`: Simulates 3 concurrent active runs; 4th request returns 429 with queue notice.
- `test_daily_budget_ceiling_block()`: Simulates `$10.01` spend in `usage_meter`; asserts `BudgetGuard` blocks subsequent LLM requests.
- `test_kill_switch_active_blocks_new_runs()`: Sets `kill_switch.active = True`; asserts run creation rejected with 503.

---

## Acceptance Criteria

```bash
pytest tests/unit/test_p05_policy.py tests/integration/test_p05_guards.py -v
# Output: 7 passed in 0.95s
```

---

## Human Actions Needed

None. Configured via environment variables with defaults.

---

## Negative Constraints

- **DO NOT** use in-memory state for rate-limiting that resets across process restarts.
- **DO NOT** allow anonymous public users to select "Maximum" tier (Tier 3 ephemeral VM requires API key).
- **DO NOT** execute LLM calls without first evaluating `BudgetGuard`.

---

## Common Mistakes

- Counting failed runs toward budget calculations rather than actual tokens consumed.
- Race conditions when multiple workers update usage counters without row locking.
- Exposing the admin kill switch endpoint without token authentication.

---

## Commit List

1. `feat(p05): concrete policy presets definition`
2. `feat(p05): postgres-backed atomic quota counters`
3. `feat(p05): llm budget and token ceiling guards`
4. `feat(p05): platform emergency kill switch guard`
5. `feat(p05): api guard enforcement middleware`
6. `feat(p05): policy and guard test suite green`

---

## Done Report

```
Part: P05
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 7 passed, 0 failed
Policy Presets: Standard, Strict, Maximum verified
Guards: Quota (5/hr), Concurrency (3 global), Budget ($10/day) verified
Kill switch: verified 503 rejection
Known gaps: None
Next part: P06 (Already planned and ready)
```
