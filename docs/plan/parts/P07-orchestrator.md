# P07 — Orchestrator

**Goal:** Implement the full run orchestrator — state machine, worker loop, all execution stages (ingest, plan, code, preflight, execute, retry, explain, claim-check, approval, seal), crash recovery, and replay/re-verify logic.

**Dependencies:** P02, P03, P04, P05, P06, P08

---

## Files to Create

| Path | Purpose |
|---|---|
| `apps/worker/worker/__init__.py` | Package init |
| `apps/worker/worker/state_machine.py` | RunStateMachine: validate_transition, apply_transition, append_event |
| `apps/worker/worker/stages/__init__.py` | Stages package init |
| `apps/worker/worker/stages/ingest.py` | Profile files, check injection, store inputs |
| `apps/worker/worker/stages/plan.py` | Call LLM plan_task prompt, store plan |
| `apps/worker/worker/stages/code.py` | Call LLM generate_code prompt, store program |
| `apps/worker/worker/stages/preflight.py` | Static analysis via ast module |
| `apps/worker/worker/stages/execute.py` | Call runner via runner_client, collect attestation |
| `apps/worker/worker/stages/explain.py` | Call LLM explain_results prompt |
| `apps/worker/worker/stages/claim_check.py` | Call claims package checker |
| `apps/worker/worker/stages/seal.py` | Build receipt, sign with notary, append ledger |
| `apps/worker/worker/loop.py` | Main worker loop: claim job, run orchestration, handle errors |
| `apps/worker/worker/recovery.py` | Startup reconciler: find stuck runs, resume or fail them |
| `apps/worker/worker/replay.py` | Replay a run for re-verify: load receipt, re-execute, compare |
| `tests/integration/test_p07_orchestrator.py` | Integration tests |

---

## Ordered Atomic Tasks

1. Write `state_machine.py` with `VALID_TRANSITIONS` table and transition validation.
   **Commit:** `feat(p07): run state machine with transition validation`

2. Write `stages/ingest.py` (deterministic file profiling: row count, schema detection, sample 5 rows, injection scan).
   **Commit:** `feat(p07): ingest stage with file profiling`

3. Write `stages/plan.py` and `stages/code.py` (call LLM gateway).
   **Commit:** `feat(p07): plan and code generation stages`

4. Write `stages/preflight.py` (ast-based: check imports, socket/subprocess calls, file access outside `/input` `/output`).
   **Commit:** `feat(p07): pre-flight static analysis`

5. Write `stages/execute.py` and `stages/explain.py`.
   **Commit:** `feat(p07): execute and explain stages`

6. Write `stages/claim_check.py` and `stages/seal.py`.
   **Commit:** `feat(p07): claim check and sealing stages`

7. Write `loop.py` with job polling (every 1 s), error handling, event emission, SSE broadcast.
   **Commit:** `feat(p07): worker loop with job polling`

8. Write `recovery.py` (on startup: find EXECUTING/PLANNING/CODING/PREFLIGHT runs older than 10 min, mark FAILED with sealed receipt).
   **Commit:** `feat(p07): crash recovery reconciler`

9. Write `replay.py`.
   **Commit:** `feat(p07): replay for re-verify`

10. Write integration tests.
    **Commit:** `feat(p07): orchestrator integration tests green`

---

## VALID_TRANSITIONS Table

```python
VALID_TRANSITIONS: dict[str, list[str]] = {
    "CREATED":           ["INGESTED", "FAILED", "CANCELED"],
    "INGESTED":          ["PLANNING", "FAILED", "CANCELED", "BLOCKED"],
    "PLANNING":          ["CODING", "FAILED", "CANCELED"],
    "CODING":            ["PREFLIGHT", "FAILED", "CANCELED"],
    "PREFLIGHT":         ["QUEUED_EXEC", "BLOCKED", "FAILED", "CANCELED"],
    "QUEUED_EXEC":       ["EXECUTING", "FAILED", "CANCELED"],
    "EXECUTING":         ["RETRYING", "EXPLAINING", "FAILED", "CANCELED"],
    "RETRYING":          ["CODING", "FAILED", "CANCELED"],
    "EXPLAINING":        ["CLAIM_CHECK", "FAILED", "CANCELED"],
    "CLAIM_CHECK":       ["AWAITING_APPROVAL", "SEALING", "FAILED"],
    "AWAITING_APPROVAL": ["SEALING", "CANCELED"],
    "SEALING":           ["COMPLETE", "FAILED"],
    "COMPLETE":          [],
    "FAILED":            [],
    "CANCELED":          [],
    "BLOCKED":           [],
    "EXPIRED":           [],
}
```

---

## Ingest Stage: `FileProfile` Schema

```python
class FileProfile(BaseModel):
    name: str
    sha256: str
    bytes: int
    mime_type: str           # "text/csv" | "application/json" | etc.
    row_count: int | None    # None for non-tabular
    column_names: list[str] | None
    sample_rows: list[dict] | None   # first 5 rows
    injection_flags: list[str]       # detected suspicious cell values
```

---

## Code Stage: `GeneratedCode` Schema

```python
class GeneratedCode(BaseModel):
    program: str              # the Python program text
    declared_outputs: list[str]   # expected output filenames
    determinism_notes: str    # how the program ensures determinism
    seed: int                 # fixed random seed used (must be 42)
```

---

## Seal Stage Pseudocode

```python
async def seal(run_id, db, notary_key, notary_key_id):
    # 1. Load all run data
    run      = await get_run(db, run_id)
    events   = await get_events(db, run_id)
    attempts = await get_attempts(db, run_id)

    # 2. Build ReceiptV1 dict WITHOUT signatures field
    receipt_dict = build_receipt(run, events, attempts)

    # 3. Canonicalize (sorted keys, no whitespace, UTF-8)
    canonical = canonicalize(receipt_dict)

    # 4. Compute receipt hash
    receipt_hash = sha256_hex(canonical)

    # 5. Sign canonical bytes with notary private key
    signature = sign(notary_key, canonical)

    # 6. Attach signatures
    receipt_dict["signatures"] = {
        "notary": {"key_id": notary_key_id, "sig": signature}
    }

    # 7. Persist to DB
    await seal_receipt(
        db, run_id,
        json.dumps(receipt_dict), receipt_hash, signature, notary_key_id
    )

    # 8. Append to public ledger (hash chain)
    prev_hash = await get_last_ledger_hash(db)
    entry = sha256_hex(
        receipt_hash.encode() +
        prev_hash.encode() +
        datetime.utcnow().isoformat().encode()
    )
    await append_ledger(db, receipt_hash, prev_hash, entry)

    # 9. Mark run COMPLETE
    await update_run_state(db, run_id, "COMPLETE")
```

> [!IMPORTANT]
> The receipt is canonicalized **without** the `signatures` field. Signing happens over those canonical bytes, then `signatures` is appended. This ordering is load-bearing — verify logic must follow the same sequence.

---

## Tests

| Test | Assertion |
|---|---|
| `test_valid_transition` | CREATED → INGESTED succeeds |
| `test_invalid_transition` | COMPLETE → PLANNING raises `ValueError` |
| `test_full_run_lifecycle` | Mock LLM+runner, run full orchestration, assert state=COMPLETE, receipt sealed |
| `test_self_healing_retry` | Mock executor fails first attempt, succeeds second, assert 2 attempts in receipt |
| `test_crash_recovery` | Create run stuck in EXECUTING, run recovery, assert state=FAILED, receipt sealed |
| `test_replay_match` | Replay sealed receipt with same code+inputs, assert MATCH verdict |

## Acceptance Criteria

```bash
pytest tests/integration/test_p07_orchestrator.py -v
# Expected: 6 passed, 0 failed (all LLM/runner calls mocked)
```

---

## Negative Constraints

- **NEVER** transition to an invalid state — always call `validate_transition` first.
- **NEVER** send full file contents to the LLM — only the `FileProfile`.
- **NEVER** skip sealing on failure — every terminal state produces a receipt.
- The worker loop **MUST** handle `KeyboardInterrupt` gracefully (seal current run, then exit).

## Common Mistakes

- Forgetting to seal on `FAILED` state.
- Not incrementing attempt counter before retry.
- Calling LLM with full file bytes instead of `FileProfile`.
- Not restoring `recovery.py` reconciler on worker startup.

---

## Commit List

1. `feat(p07): run state machine with transition validation`
2. `feat(p07): ingest stage with file profiling`
3. `feat(p07): plan and code generation stages`
4. `feat(p07): pre-flight static analysis`
5. `feat(p07): execute and explain stages`
6. `feat(p07): claim check and sealing stages`
7. `feat(p07): worker loop with job polling`
8. `feat(p07): crash recovery reconciler`
9. `feat(p07): replay for re-verify`
10. `feat(p07): orchestrator integration tests green`

---

## Done Report

```
Part: P07
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 6 passed, 0 failed
Full run lifecycle: verified (mocked)
Crash recovery: verified
Replay: verified
Known gaps: Real LLM calls require Vultr key (P06 Human Action)
Next part: P08
```
