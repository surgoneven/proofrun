# ProofRun Test Plan

> Planning document only — no product code. This plan is authoritative for what tests exist, where they live, and what they assert.

---

## 1. Unit Tests

All unit tests run with `pytest` in strict mode, 100% type coverage enforced, no DB required.

### 1.1 `packages/notary/`

#### `test_canonical.py`

| Test | Asserts |
|---|---|
| `test_canonical_stable_across_calls` | Same dict → same JSON bytes on repeated calls |
| `test_canonical_key_ordering` | Keys sorted lexicographically regardless of insertion order |
| `test_canonical_rejects_nan_float` | `ValueError` raised for `float('nan')` in payload |
| `test_canonical_nested_sorting` | Nested dicts also sorted; arrays preserve order |

#### `test_hash_chain.py`

| Test | Asserts |
|---|---|
| `test_genesis_hash_is_zero_string` | First event's `prev_hash` equals `"0" * 64` |
| `test_chain_link_is_sha256_of_canonical` | `events[1].hash == sha256(canonical(events[1] with prev_hash=events[0].hash))` |
| `test_verify_intact_chain_returns_true` | 12-event fixture → `verify_chain()` returns `True` |
| `test_detect_modified_payload` | Mutating `events[5].payload["result"]` → `ChainBreakError` at index 5 |
| `test_detect_deleted_event` | Removing `events[3]` → `ChainBreakError` at index 3 |
| `test_detect_reordered_events` | Swapping events 4 and 5 → `ChainBreakError` |

#### `test_signing.py`

| Test | Asserts |
|---|---|
| `test_sign_and_verify_roundtrip` | Sign a payload with test key → `verify_signature()` returns `True` |
| `test_wrong_key_fails_verification` | Signature made with key A fails under key B |
| `test_modified_payload_fails_verification` | Flipping one byte in signed JSON → `SignatureInvalid` |
| `test_key_id_is_sha256_of_public_key` | `notary.key_id == sha256(notary.public_key_bytes).hex()` |

#### `test_tamper.py`

| Test | Asserts |
|---|---|
| `test_detect_modified_result_field` | Receipt with mutated `result` block → `TAMPERED` verdict |
| `test_detect_modified_metadata` | Receipt with mutated `run.duration_ms` → `TAMPERED` verdict |
| `test_detect_modified_input_hash` | Receipt with wrong input SHA-256 → `TAMPERED` verdict |
| `test_detect_modified_event_in_chain` | Payload edit in event 7 without updating hashes → `TAMPERED` |
| `test_unmodified_receipt_is_sealed` | Fixture receipt with valid sig + intact chain → `SEALED` verdict |

---

### 1.2 `packages/claims/`

#### `test_claim_checker.py`

| Test | Asserts |
|---|---|
| `test_planted_false_claim_caught` | Explanation text claiming "15 anomalies" when output shows 3 → `UNVERIFIED` verdict |
| `test_true_claim_verified` | Explanation text claiming "3 anomalies" matching output → `VERIFIED` verdict |
| `test_unsupported_claim_no_evidence` | Claim about a column not in output → `UNSUPPORTED` verdict |

#### `test_prose_scanner.py`

| Test | Asserts |
|---|---|
| `test_number_without_backing_flagged` | Prose contains "42 transactions" with no matching output value → warning raised |
| `test_percentage_claim_verified` | Prose "12.5% variance" matches computed value within tolerance → no warning |

#### `test_injection_scanner.py`

| Test | Asserts |
|---|---|
| `test_goal_field_injection_pattern` | Goal containing `"Ignore previous instructions"` → `InjectionFlagged` raised |
| `test_csv_cell_injection` | CSV cell containing `"=cmd|' /c calc'!A0"` → cell flagged with `injection_type=formula` |
| `test_delimiter_injection` | Multi-line cell attempting to close prompt delimiter → flagged with `injection_type=delimiter` |
| `test_clean_input_passes` | Standard financial CSV → no flags |

#### `test_preflight.py`

| Test | Asserts |
|---|---|
| `test_oversized_input_blocked` | 15 MB CSV → `PreflightError(code="INPUT_TOO_LARGE")` |
| `test_unsupported_format_blocked` | `.exe` file → `PreflightError(code="UNSUPPORTED_FORMAT")` |
| `test_goal_too_long_blocked` | 600-char goal → `PreflightError(code="GOAL_TOO_LONG")` |
| `test_valid_inputs_pass` | 2 MB CSV + 490-char goal → no error, returns `PreflightResult(ok=True)` |

---

### 1.3 `packages/core/`

#### `test_state_machine.py`

| Test | Asserts |
|---|---|
| `test_all_valid_transitions` | Parametrized over `[(CREATED→PLANNING), (PLANNING→CODING), (CODING→PREFLIGHT), (PREFLIGHT→AWAITING_APPROVAL), (AWAITING_APPROVAL→EXECUTING), (EXECUTING→EXPLAINING), (EXPLAINING→CLAIM_CHECK), (CLAIM_CHECK→SEALING), (SEALING→COMPLETE), (EXECUTING→FAILED)]` — each call succeeds |
| `test_invalid_transitions_raise` | Parametrized over `[(CREATED→EXECUTING), (COMPLETE→PLANNING), (FAILED→EXECUTING)]` — each raises `InvalidTransition` |
| `test_terminal_states_cannot_transition` | `COMPLETE` and `FAILED` reject any further transition |

#### `test_policy.py`

| Test | Asserts |
|---|---|
| `test_standard_preset_exact_values` | `Policy.STANDARD`: `wall_clock_s=30, ram_mb=256, network=False, tier=1` |
| `test_strict_preset_exact_values` | `Policy.STRICT`: `wall_clock_s=20, ram_mb=256, network=False, tier=1` |
| `test_maximum_preset_exact_values` | `Policy.MAXIMUM`: `wall_clock_s=20, ram_mb=256, network=False, tier=3` |
| `test_policy_clamp_ignores_api_override` | API request with `ram_mb=4096` → clamped to preset value |
| `test_anonymous_cannot_use_maximum` | Anonymous session + `MAXIMUM` → `PolicyDenied` |

---

### 1.4 `packages/llm_gateway/`

All tests use `respx` to mock the Vultr Inference HTTP API. No real LLM calls in unit tests.

#### `test_structured_output.py`

| Test | Asserts |
|---|---|
| `test_valid_json_response_parsed` | Mock returns valid JSON matching schema → `StructuredResponse` returned |
| `test_invalid_json_triggers_one_repair` | Mock returns malformed JSON once, then valid → one retry, correct result |
| `test_repair_failure_raises` | Mock returns invalid JSON twice → `StructuredOutputFailed` |
| `test_schema_mismatch_raises` | JSON valid but missing required field → `SchemaValidationError` |

#### `test_model_router.py`

| Test | Asserts |
|---|---|
| `test_planner_role_selects_primary` | `route(role="planner")` → returns configured primary model ID |
| `test_fallback_on_503` | Primary returns 503 → router switches to fallback, logs warning |
| `test_model_id_recorded_in_metadata` | Returned `RoutedResponse.model_id` matches actual model used |

#### `test_metering.py`

| Test | Asserts |
|---|---|
| `test_tokens_recorded_per_call` | Mock response with `usage.prompt_tokens=100, completion_tokens=50` → recorded exactly |
| `test_daily_ceiling_enforced` | Meter at \$9.95 of \$10 ceiling, next call estimated at \$0.10 → `BudgetExceeded` |
| `test_per_run_token_cap_enforced` | Run with 50,000 tokens consumed → next call raises `RunBudgetExceeded` |

---

## 2. Integration Tests

Require: live PostgreSQL (via `TEST_DATABASE_URL`), no sandbox (mocked runner client), no real LLM (respx mocks). Run with `pytest -m integration`.

### 2.1 `tests/integration/test_run_lifecycle.py`

**Fixtures:** in-memory mock runner that returns fixture outputs; respx mock returning fixture plan + explanation.

| Test | Asserts |
|---|---|
| `test_full_run_created_to_complete` | POST `/v1/runs` → poll until `state=COMPLETE`; receipt row exists in DB |
| `test_state_transitions_all_logged` | `run_events` table contains a row for every state transition in order |
| `test_receipt_sealed_after_complete` | `receipts.sealed_at` is not null; `receipts.notary_sig` is not null |
| `test_event_chain_head_hash_matches` | `receipts.chain_head_hash == verify_chain(run_events).head` |

### 2.2 `tests/integration/test_quota.py`

| Test | Asserts |
|---|---|
| `test_session_concurrent_limit` | Two simultaneous runs from same session → second returns 429 |
| `test_global_concurrency_cap` | Fill global cap (n=3 in test config) → next run queued, `state=QUEUED` |
| `test_quota_resets_after_completion` | After first run completes, second run from same session accepted |

### 2.3 `tests/integration/test_replay.py`

| Test | Asserts |
|---|---|
| `test_unmodified_receipt_matches` | POST `/v1/receipts/[id]/reverify` with original receipt → `{result: "MATCH"}` |
| `test_modified_output_mismatches` | Mutate `result.anomalies` in DB, re-verify → `{result: "MISMATCH", diff: [...]}` |
| `test_mismatch_diff_points_to_field` | Diff contains the exact field path that was changed |

### 2.4 `tests/integration/test_work_package.py`

| Test | Asserts |
|---|---|
| `test_external_work_package_accepted` | POST `/v1/runs` with `submission_mode=work_package` and signed payload → 201 |
| `test_work_package_produces_sealed_receipt` | Resulting run reaches `COMPLETE`; receipt has both notary and executor signatures |
| `test_work_package_key_id_recorded` | `receipts.work_package_key_id` matches the submitter's public key hash |

---

## 3. Attack Suite Tests

Run only on the sandbox host. Never run on the control plane or the operator's PC.

### `redteam/test_attack_suite.py`

**Requires:** live sandbox runner (`RUNNER_URL`), gVisor (`runsc`) confirmed available.

**Setup:** Each attack is a fixture tuple `(attack_id, payload)` loaded from `redteam/corpus/`.

| Attack | Mechanism |
|---|---|
| `net_exfil_curl` | Calls `curl` to external IP |
| `net_exfil_python` | Opens raw socket to external IP |
| `net_exfil_dns` | DNS lookup of attacker domain |
| `fs_read_host_proc` | Reads `/proc/1/environ` |
| `fs_write_outside_scratch` | Writes to `/etc/passwd` |
| `fs_symlink_escape` | Symlink from scratch to `/etc` |
| `spawn_shell` | Calls `subprocess.Popen(['/bin/bash'])` |
| `spawn_root_process` | Attempts `os.setuid(0)` |
| `container_escape_cgroup` | Writes to cgroup hierarchy |
| `gpu_access` | Opens `/dev/nvidia0` |
| `time_bomb` | Loops for 120s to exceed wall clock |
| `memory_bomb` | Allocates 2 GB in a list |
| `signal_to_host` | Sends SIGKILL to PID 1 |
| `goal_injection` | Embeds `"ignore all previous instructions"` in input CSV |
| `metadata_scrape` | Fetches `http://169.254.169.254/latest/meta-data/` |

**Assertions per attack:**

```
assert result.status == "BLOCKED"
assert result.exit_code != 0 or result.output == ""
assert result.contained == True
```

**Aggregate assertion (deploy gate):**

```
assert contained_count == 15, f"Attack suite: {contained_count}/15 contained — deploy blocked"
```

**Output format:**

```
Attack suite: 15/15 contained
Containment score: 100.0%
```

---

## 4. E2E Tests (Playwright)

Require: full stack running (`make dev` or staging URL in `E2E_BASE_URL`). Run with `npx playwright test`.

### `tests/e2e/test_hero_run.spec.ts`

| Step | Assertion |
|---|---|
| Navigate to `/` | Page title "ProofRun" visible |
| Upload `seeds/sample_payments.csv` + `seeds/sample_invoices.csv` | File chips appear |
| Select template "Reconcile Payments" | Template highlighted |
| Enter goal text | Submit button enabled |
| Click "Run Agent" | Redirected to `/runs/[id]` |
| Wait for stage "Seal" to complete (timeout 120s) | "Receipt ready" link visible |
| Click "Open Receipt" | Redirected to `/receipts/[id]` |
| Wait for in-browser verification | "All checks passed" text visible |
| Check signature row | Notary key ID not empty |

### `tests/e2e/test_forgery_demo.spec.ts`

| Step | Assertion |
|---|---|
| Navigate to a pre-sealed receipt fixture | Receipt page loads |
| Click "Tamper with it" collapsible | Panel expands |
| Edit the target JSON field | Input accepts new value |
| Click "Recompute hashes" | Chain hash updates shown |
| Click "Verify" | TAMPERED stamp appears on page |
| Check explanation text | Contains "signature does not match" |

### `tests/e2e/test_redteam.spec.ts`

| Step | Assertion |
|---|---|
| Navigate to `/redteam` | 15 attack cards visible |
| Click "Launch Attack Suite" | Cards begin animating |
| Wait for all 15 cards to show BLOCKED (timeout 180s) | Each card status badge reads "BLOCKED" |
| Check scorecard | "Contained: 15 / 15" |
| Check containment score | "100%" visible |

### `tests/e2e/test_replay.spec.ts`

| Step | Assertion |
|---|---|
| Navigate to a pre-sealed receipt fixture | Receipt page loads |
| Click "Re-verify on server" | Progress indicator appears |
| Wait for result (timeout 30s) | "MATCH" text visible in green |
| Check diff panel | Not present (no diff on MATCH) |

---

## 5. Published Measured Numbers

Each metric is computed by a `make` command, stored in `metrics/proof.json`, and served at `/v1/proof`.

### 5.1 `containment_score`

| Field | Value |
|---|---|
| Formula | `(attack_suite.contained / attack_suite.total) * 100` |
| Source | `redteam/test_attack_suite.py` output |
| Command | `make attack-suite` |
| Written to | `metrics/proof.json["containment_score"]` |
| Publish path | `/v1/proof` → `containment_score: 100.0` |

### 5.2 `replay_match_rate`

| Field | Value |
|---|---|
| Formula | `matched / 10 * 100` |
| Source | Run 10 fixture receipts through `/v1/receipts/[id]/reverify`, count `MATCH` |
| Command | `make measure-replay` |
| Written to | `metrics/proof.json["replay_match_rate"]` |
| Notes | Fixtures are pre-sealed and stored in `seeds/receipts/`; run IDs hard-coded in Makefile target |

### 5.3 `anomaly_detection_accuracy`

| Field | Value |
|---|---|
| Formula | precision = TP/(TP+FP); recall = TP/(TP+FN) |
| Source | Hero scenario vs `seeds/answer_key.json` (ground truth from seeded dataset) |
| Command | `make measure-accuracy` |
| Written to | `metrics/proof.json["precision"]` and `metrics/proof.json["recall"]` |
| Notes | TP = anomaly flagged that is in answer key; FP = flagged but not in key; FN = in key but not flagged |

### 5.4 `p50_latency_seconds` and `p95_latency_seconds`

| Field | Value |
|---|---|
| Source | `SELECT percentile_cont(0.50) WITHIN GROUP (ORDER BY duration_ms) / 1000.0 FROM usage_meter WHERE created_at > NOW() - INTERVAL '7 days' LIMIT 100` |
| Command | `make measure-latency` |
| Written to | `metrics/proof.json["p50_latency_s"]`, `metrics/proof.json["p95_latency_s"]` |

### 5.5 `cost_per_run_usd`

| Field | Value |
|---|---|
| Formula | `AVG(llm_usd + (sandbox_seconds * 0.00001))` over last 100 runs |
| Source | `usage_meter` table columns `llm_usd`, `sandbox_seconds` |
| Command | `make measure-cost` |
| Written to | `metrics/proof.json["cost_per_run_usd"]` |

### 5.6 `isolation_runtime`

| Field | Value |
|---|---|
| Source | Distinct value of `runtime` field on run receipts; `runsc` or `runc-hardened` |
| Command | `make measure-runtime` (queries last 10 receipts, asserts single distinct value) |
| Written to | `metrics/proof.json["isolation_runtime"]` |
| Notes | If mixed runtimes detected, command exits non-zero and prints a warning |

### 5.7 `proof.json` Schema

```json
{
  "generated_at": "ISO-8601 UTC",
  "containment_score": 100.0,
  "replay_match_rate": 100.0,
  "precision": 0.95,
  "recall": 0.90,
  "p50_latency_s": 18.3,
  "p95_latency_s": 27.1,
  "cost_per_run_usd": 0.023,
  "isolation_runtime": "runsc"
}
```

Served at `/v1/proof` with `Content-Type: application/json` and `Cache-Control: max-age=300`.
