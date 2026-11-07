"""Integration tests for ProofRun Part P02: Data Layer.

Verifies:
1. Session and run creation (CREATED state)
2. Hash-chained run event appending and ordering
3. DB engine triggers enforcing append-only immutability on run_events, ledger, receipts
4. Concurrent job claiming with SELECT FOR UPDATE SKIP LOCKED
5. Retention cleanup deleting expired artifacts while strictly preserving receipts
"""

from __future__ import annotations

import asyncio
import os
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from proofrun_core.db import get_engine, get_session_factory, normalize_database_url
from proofrun_core.enums import EventKind, RunState
from proofrun_core.models import Job
from proofrun_core.repositories import (
    append_event,
    append_ledger,
    claim_next_job,
    create_artifact,
    create_job,
    create_run,
    create_session,
    delete_expired_artifacts,
    get_receipt,
    get_run,
    list_events,
    seal_receipt,
)


@pytest.fixture
def database_url() -> str:
    """Read database URL from environment."""
    return normalize_database_url(os.getenv("DATABASE_URL"))


@pytest.fixture
async def session_factory(
    database_url: str,
) -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    """Provide session factory for testing."""
    engine = get_engine(database_url)
    factory = get_session_factory(engine)
    yield factory
    await engine.dispose()


@pytest.fixture
async def db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    """Provide a single test session."""
    async with session_factory() as session:
        yield session


# ============================================================================
# Test Cases
# ============================================================================


@pytest.mark.asyncio
async def test_create_session_and_run(db_session: AsyncSession) -> None:
    """Creates a session, enqueues a run, asserts initial state is CREATED."""
    ip_hash = f"test_ip_{uuid.uuid4().hex[:8]}"
    session = await create_session(db_session, ip_hash=ip_hash)
    assert session.id is not None
    assert session.ip_hash == ip_hash
    await db_session.commit()

    run = await create_run(
        db_session,
        session_id=session.id,
        goal="Reconcile bank.csv vs invoices.csv",
        template="finance_reconcile",
        policy="standard",
    )
    assert run.id is not None
    assert run.state == RunState.CREATED.value
    assert run.template == "finance_reconcile"
    assert run.retention_expires_at > datetime.now(UTC)
    await db_session.commit()

    loaded = await get_run(db_session, run.id)
    assert loaded is not None
    assert loaded.id == run.id
    assert loaded.state == "CREATED"


@pytest.mark.asyncio
async def test_append_event_chain_success(db_session: AsyncSession) -> None:
    """Appends 3 events with valid prev_hash values and reads them back sorted by sequence."""
    session = await create_session(db_session, ip_hash="chain_test_ip")
    run = await create_run(db_session, session_id=session.id, goal="Event chain test")
    await db_session.commit()

    genesis_hash = f"genesis_{run.id}"
    h1 = f"hash_seq1_{uuid.uuid4().hex[:12]}"
    h2 = f"hash_seq2_{uuid.uuid4().hex[:12]}"
    h3 = f"hash_seq3_{uuid.uuid4().hex[:12]}"

    e1 = await append_event(
        db_session,
        run_id=run.id,
        seq=1,
        kind=EventKind.RUN_PLANNING_START.value,
        payload={"attempt_index": 0},
        prev_hash=genesis_hash,
        hash=h1,
    )
    await append_event(
        db_session,
        run_id=run.id,
        seq=2,
        kind=EventKind.RUN_CODING_START.value,
        payload={"attempt_index": 0},
        prev_hash=h1,
        hash=h2,
    )
    await append_event(
        db_session,
        run_id=run.id,
        seq=3,
        kind=EventKind.RUN_EXEC_START.value,
        payload={"attempt_index": 0, "job_id": str(uuid.uuid4())},
        prev_hash=h2,
        hash=h3,
    )
    await db_session.commit()

    events = await list_events(db_session, run.id)
    assert len(events) == 3
    assert [e.seq for e in events] == [1, 2, 3]
    assert events[0].hash == e1.hash
    assert events[1].prev_hash == events[0].hash
    assert events[2].prev_hash == events[1].hash


@pytest.mark.asyncio
async def test_run_events_append_only_trigger(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Attempts to execute UPDATE and DELETE on run_events and asserts trigger exception."""
    async with session_factory() as db:
        session = await create_session(db, ip_hash="trigger_test_ip")
        run = await create_run(db, session_id=session.id, goal="Trigger test")
        await append_event(
            db,
            run_id=run.id,
            seq=1,
            kind=EventKind.RUN_STATE_CHANGED.value,
            payload={"from": "CREATED", "to": "INGESTED"},
            prev_hash="genesis",
            hash=f"hash_{uuid.uuid4().hex}",
        )
        await db.commit()
        run_id = run.id

    # Attempt UPDATE in its own session - must fail via trigger
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text(
                    "UPDATE run_events SET payload = '{\"tampered\": true}' "
                    "WHERE run_id = :rid AND seq = 1"
                ),
                {"rid": run_id},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()

    # Attempt DELETE in its own session - must fail via trigger
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text("DELETE FROM run_events WHERE run_id = :rid AND seq = 1"),
                {"rid": run_id},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_job_queue_skip_locked(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Two concurrent async tasks claim distinct jobs without blocking."""
    # Seed two pending jobs in an isolated session
    async with session_factory() as db:
        job1 = await create_job(db, kind="exec_program", payload={"task": "job_1"})
        job2 = await create_job(db, kind="exec_program", payload={"task": "job_2"})
        await db.commit()
        id1, id2 = job1.id, job2.id

    async def worker_claim(worker_id: str) -> Job | None:
        async with session_factory() as session:
            claimed = await claim_next_job(session, worker_id=worker_id)
            await session.commit()
            return claimed

    # Run two workers concurrently
    result1, result2 = await asyncio.gather(
        worker_claim("worker_alpha"),
        worker_claim("worker_beta"),
    )

    assert result1 is not None, "Worker alpha must claim a job"
    assert result2 is not None, "Worker beta must claim a job"
    assert result1.id != result2.id, "Workers must claim distinct jobs via SKIP LOCKED"
    claimed_ids = {result1.id, result2.id}
    assert id1 in claimed_ids
    assert id2 in claimed_ids


@pytest.mark.asyncio
async def test_ledger_append_only_trigger(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Verifies UPDATE and DELETE on ledger raises trigger exception."""
    async with session_factory() as db:
        entry = await append_ledger(
            db,
            receipt_hash=f"receipt_{uuid.uuid4().hex}",
            prev_hash="genesis_ledger",
            entry_hash=f"entry_{uuid.uuid4().hex}",
        )
        await db.commit()
        seq = entry.seq

    # Attempt UPDATE
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text("UPDATE ledger SET receipt_hash = 'tampered' WHERE seq = :seq"),
                {"seq": seq},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()

    # Attempt DELETE
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text("DELETE FROM ledger WHERE seq = :seq"),
                {"seq": seq},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_receipts_append_only_trigger(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Verifies UPDATE and DELETE on receipts raises trigger exception."""
    async with session_factory() as db:
        session = await create_session(db, ip_hash="receipt_trigger_ip")
        run = await create_run(db, session_id=session.id, goal="Receipt trigger test")
        receipt = await seal_receipt(
            db,
            run_id=run.id,
            canonical_json='{"status": "COMPLETE"}',
            receipt_hash=f"rcpthash_{uuid.uuid4().hex}",
            sig="ed25519_test_sig",
            key_id="notary-key-01",
        )
        await db.commit()
        receipt_id = receipt.id

    # Attempt UPDATE
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text("UPDATE receipts SET signature = 'forged_sig' WHERE id = :id"),
                {"id": receipt_id},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()

    # Attempt DELETE
    async with session_factory() as db:
        with pytest.raises(DBAPIError) as exc_info:
            await db.execute(
                text("DELETE FROM receipts WHERE id = :id"),
                {"id": receipt_id},
            )
            await db.commit()
        assert "append-only" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_retention_job_deletes_artifacts_not_receipts(db_session: AsyncSession) -> None:
    """Retention cleanup deletes expired artifacts but strictly preserves receipts."""
    session = await create_session(db_session, ip_hash="retention_test_ip")
    # Create an already-expired run
    run = await create_run(
        db_session,
        session_id=session.id,
        goal="Retention test",
        retention_days=-1,  # expired yesterday
    )
    # Add an artifact to expired run
    await create_artifact(
        db_session,
        run_id=run.id,
        attempt_idx=0,
        name="temp_output.csv",
        artifact_class="STRICT",
        sha256="fake_sha256",
        bytes_count=1024,
        storage_ref="local:///artifacts/temp_output.csv",
    )
    # Seal a receipt for this run
    receipt = await seal_receipt(
        db_session,
        run_id=run.id,
        canonical_json='{"retention": "permanent"}',
        receipt_hash=f"rcpt_retention_{uuid.uuid4().hex}",
        sig="permanent_sig",
        key_id="notary-key-01",
    )
    # Append a ledger entry
    ledger_entry = await append_ledger(
        db_session,
        receipt_hash=receipt.receipt_hash,
        prev_hash="genesis",
        entry_hash=f"ledger_entry_{uuid.uuid4().hex}",
    )
    await db_session.commit()

    # Execute retention cleanup
    deleted_count = await delete_expired_artifacts(db_session)
    assert deleted_count >= 1, "Must delete expired artifact"
    await db_session.commit()

    # Verify artifact is gone
    check_art = await db_session.execute(
        text("SELECT count(*) FROM artifacts WHERE run_id = :rid"),
        {"rid": run.id},
    )
    assert check_art.scalar() == 0, "Artifact must be removed"

    # Verify receipt STILL EXISTS (never deleted)
    preserved_receipt = await get_receipt(db_session, receipt.id)
    assert preserved_receipt is not None, "Receipt must NEVER be deleted by retention"
    assert preserved_receipt.id == receipt.id

    # Verify ledger STILL EXISTS (never deleted)
    check_ledger = await db_session.execute(
        text("SELECT count(*) FROM ledger WHERE seq = :seq"),
        {"seq": ledger_entry.seq},
    )
    assert check_ledger.scalar() == 1, "Ledger entry must NEVER be deleted by retention"


def test_migration_upgrade_downgrade() -> None:
    """Verifies that alembic upgrade and downgrade both execute cleanly."""
    from alembic import command
    from alembic.config import Config

    config = Config("packages/core/alembic.ini")
    # Downgrade to base
    command.downgrade(config, "base")
    # Re-upgrade to head
    command.upgrade(config, "head")
