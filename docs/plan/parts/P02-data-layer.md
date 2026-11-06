# P02 — Data Layer (PostgreSQL & Alembic)

**Goal:** Create the complete PostgreSQL schema, Alembic migration pipeline, SQLAlchemy 2.0 async ORM models, asynchronous repositories, and append-only database triggers for the hash-chained event log and public ledger.

**Why it matters for judging:** Provides the cryptographic system of record (FR-14, FR-16, FR-20). The database triggers enforce that events and ledger records are physically immutable and append-only at the database engine level.

**Dependencies:** P00 (workspace configuration).

---

## Files to Create

| Path | Purpose |
|---|---|
| `packages/core/proofrun_core/models.py` | SQLAlchemy 2.0 mapped ORM models (15 tables) |
| `packages/core/proofrun_core/enums.py` | Enums: `RunState`, `EventKind`, `PolicyPreset`, `Verdict` |
| `packages/core/proofrun_core/db.py` | Async engine and session factory (`asyncpg`) |
| `packages/core/proofrun_core/repositories.py` | Async repository functions for all database entities |
| `packages/core/alembic.ini` | Alembic migration configuration |
| `packages/core/migrations/env.py` | Async Alembic migration environment |
| `packages/core/migrations/versions/0001_initial_schema.py` | Complete initial migration with triggers |
| `tests/integration/test_p02_data_layer.py` | Integration test suite for CRUD and append-only triggers |

---

## Ordered Atomic Tasks

1. Define `enums.py` with typed string enums matching `01-CONTRACTS.md §2` and `§3`.
   **Commit:** `feat(p02): domain enums and state definitions`

2. Write `models.py` with SQLAlchemy 2.0 `Mapped` columns and constraints for all 15 tables (`01-CONTRACTS.md §7`).
   **Commit:** `feat(p02): sqlalchemy async orm models`

3. Set up Alembic async environment and generate `0001_initial_schema.py` migration script including append-only SQL triggers.
   **Commit:** `feat(p02): initial alembic migration with immutable triggers`

4. Write `repositories.py` with async functions for runs, events, attempts, receipts, jobs, and ledger entries.
   **Commit:** `feat(p02): async database repositories`

5. Write and execute integration tests in `tests/integration/test_p02_data_layer.py` verifying transactions and trigger protections.
   **Commit:** `feat(p02): database layer integration tests green`

---

## Append-Only Trigger Logic (Migration SQL)

```sql
CREATE OR REPLACE FUNCTION enforce_append_only()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Table % is append-only: updates and deletes are prohibited.', TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_run_events_append_only
BEFORE UPDATE OR DELETE ON run_events
FOR EACH ROW EXECUTE FUNCTION enforce_append_only();

CREATE TRIGGER trg_ledger_append_only
BEFORE UPDATE OR DELETE ON ledger
FOR EACH ROW EXECUTE FUNCTION enforce_append_only();
```

---

## Key Repository Signatures (`repositories.py`)

```python
async def create_run(
    db: AsyncSession, session_id: UUID, goal: str, template: str | None, policy: str
) -> Run: ...

async def append_event(
    db: AsyncSession, run_id: UUID, seq: int, kind: str, payload: dict, prev_hash: str, hash: str
) -> RunEvent: ...

async def claim_next_job(db: AsyncSession, worker_id: str) -> Job | None: ...

async def seal_receipt(
    db: AsyncSession, run_id: UUID, canonical_json: str, receipt_hash: str, sig: str, key_id: str
) -> Receipt: ...

async def append_ledger(
    db: AsyncSession, receipt_hash: str, prev_hash: str, entry_hash: str
) -> LedgerEntry: ...
```

---

## Tests to Write First (`tests/integration/test_p02_data_layer.py`)

- `test_create_session_and_run()`: Creates a session, enqueues a run, asserts initial state is `CREATED`.
- `test_append_event_chain_success()`: Appends 3 events with valid `prev_hash` values and reads them back sorted by sequence.
- `test_run_events_append_only_trigger()`: Attempts to execute `UPDATE run_events SET payload = ...` and asserts `ProgrammingError` / trigger exception.
- `test_job_queue_skip_locked()`: Two concurrent async tasks execute `claim_next_job()` and receive distinct jobs without blocking.
- `test_ledger_append_only_trigger()`: Verifies `DELETE FROM ledger` raises exception.

---

## Acceptance Criteria

```bash
# Execute Alembic migration:
alembic -c packages/core/alembic.ini upgrade head

# Run tests:
pytest tests/integration/test_p02_data_layer.py -v
# Output: 5 passed in 0.82s
```

---

## Human Actions Needed

None. Uses local test PostgreSQL or dockerized PostgreSQL on VM-A.

---

## Negative Constraints

- **NEVER** use synchronous DB drivers (`psycopg2`); use `asyncpg`.
- **NEVER** permit SQL injection; always use parameterized queries and SQLAlchemy expressions.
- **NEVER** drop append-only triggers on `run_events` or `ledger`.

---

## Common Mistakes

- Using `datetime.now()` without timezone (must always be `timezone=True` UTC).
- Omitting `FOR UPDATE SKIP LOCKED` on job queue polling queries.
- Forgetting to register models in Alembic `env.py` target metadata.

---

## Commit List

1. `feat(p02): domain enums and state definitions`
2. `feat(p02): sqlalchemy async orm models`
3. `feat(p02): initial alembic migration with immutable triggers`
4. `feat(p02): async database repositories`
5. `feat(p02): database layer integration tests green`

---

## Done Report

```
Part: P02
Completed: YYYY-MM-DDTHH:MM BDT
Tests: 5 passed, 0 failed
Migrations: 0001_initial_schema applied
Triggers: verified run_events and ledger are append-only
Known gaps: None
Next part: P03
```
