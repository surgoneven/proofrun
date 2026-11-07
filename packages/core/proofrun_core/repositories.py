"""Async database repositories for ProofRun.

Provides typed async operations for all database entities, enforcing
state transitions, hash chaining, and append-only constraints.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from proofrun_core.models import (
    Artifact,
    Job,
    Ledger,
    Receipt,
    Run,
    RunAttempt,
    RunEvent,
    RunInput,
    Session,
    Verification,
)

DEFAULT_POLICY_SNAPSHOT: dict[str, Any] = {
    "preset": "standard",
    "limits": {
        "memory_mb": 512,
        "cpu_quota_percent": 50,
        "pids_limit": 64,
        "wall_clock_seconds": 60,
        "output_bytes_cap": 10485760,
        "artifact_count_max": 10,
        "max_attempts": 3,
        "stdout_bytes_cap": 1048576,
        "stderr_bytes_cap": 524288,
        "tmpfs_mb": 128,
    },
    "flags": {
        "require_no_unverified_claims": False,
        "high_severity_preflight_blocks": False,
        "tier": 2,
    },
}


# ============================================================================
# Session Repositories
# ============================================================================


async def create_session(
    db: AsyncSession,
    ip_hash: str,
    hour_bucket: datetime | None = None,
) -> Session:
    """Create a new browser session."""
    now = datetime.now(UTC)
    bucket = hour_bucket or now.replace(minute=0, second=0, microsecond=0)
    session = Session(
        ip_hash=ip_hash,
        runs_this_hour=0,
        hour_bucket=bucket,
    )
    db.add(session)
    await db.flush()
    return session


async def get_session(db: AsyncSession, session_id: uuid.UUID) -> Session | None:
    """Fetch session by ID."""
    stmt = select(Session).where(Session.id == session_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


# ============================================================================
# Run Repositories
# ============================================================================


async def create_run(
    db: AsyncSession,
    session_id: uuid.UUID,
    goal: str,
    template: str | None = None,
    policy: str = "standard",
    policy_snapshot: dict[str, Any] | None = None,
    retention_days: int = 7,
) -> Run:
    """Create and persist a new run in CREATED state."""
    now = datetime.now(UTC)
    expires = now + timedelta(days=retention_days)
    snapshot = policy_snapshot or DEFAULT_POLICY_SNAPSHOT

    run = Run(
        session_id=session_id,
        template=template or "finance_reconcile",
        goal=goal,
        state="CREATED",
        policy_preset=policy,
        policy_snapshot=snapshot,
        retention_expires_at=expires,
    )
    db.add(run)
    await db.flush()
    return run


async def get_run(db: AsyncSession, run_id: uuid.UUID) -> Run | None:
    """Fetch run by ID."""
    stmt = select(Run).where(Run.id == run_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def update_run_state(
    db: AsyncSession,
    run_id: uuid.UUID,
    state: str,
    finished_at: datetime | None = None,
) -> Run | None:
    """Update a run's state and optionally terminal timestamp."""
    run = await get_run(db, run_id)
    if run is None:
        return None
    run.state = state
    if finished_at is not None:
        run.finished_at = finished_at
    await db.flush()
    return run


# ============================================================================
# Run Inputs and Attempts
# ============================================================================


async def create_run_input(
    db: AsyncSession,
    run_id: uuid.UUID,
    name: str,
    sha256: str,
    bytes_count: int,
    storage_ref: str,
    profile: dict[str, Any] | None = None,
) -> RunInput:
    """Record an uploaded input file for a run."""
    run_input = RunInput(
        run_id=run_id,
        name=name,
        sha256=sha256,
        bytes=bytes_count,
        storage_ref=storage_ref,
        profile=profile,
    )
    db.add(run_input)
    await db.flush()
    return run_input


async def create_run_attempt(
    db: AsyncSession,
    run_id: uuid.UUID,
    idx: int,
    program_text: str,
    program_sha256: str,
    preflight: dict[str, Any],
    attestation: dict[str, Any] | None = None,
    status: str = "pending",
    usage: dict[str, Any] | None = None,
) -> RunAttempt:
    """Create a code execution attempt."""
    attempt = RunAttempt(
        run_id=run_id,
        idx=idx,
        program_text=program_text,
        program_sha256=program_sha256,
        preflight=preflight,
        attestation=attestation,
        status=status,
        usage=usage,
    )
    db.add(attempt)
    await db.flush()
    return attempt


# ============================================================================
# Event Repositories (Append-Only)
# ============================================================================


async def append_event(
    db: AsyncSession,
    run_id: uuid.UUID,
    seq: int,
    kind: str,
    payload: dict[str, Any],
    prev_hash: str,
    hash: str,
) -> RunEvent:
    """Append a hash-chained event to run_events.

    Updates and deletes are forbidden at the database engine level via trigger.
    """
    event = RunEvent(
        run_id=run_id,
        seq=seq,
        kind=kind,
        payload=payload,
        prev_hash=prev_hash,
        hash=hash,
    )
    db.add(event)
    await db.flush()
    return event


async def list_events(db: AsyncSession, run_id: uuid.UUID) -> list[RunEvent]:
    """Retrieve all events for a run ordered by sequence number."""
    stmt = select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq.asc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


# ============================================================================
# Job Queue Repositories (SKIP LOCKED)
# ============================================================================


async def create_job(
    db: AsyncSession,
    kind: str,
    payload: dict[str, Any],
    run_id: uuid.UUID | None = None,
    run_after: datetime | None = None,
) -> Job:
    """Enqueue a background job."""
    now = datetime.now(UTC)
    job = Job(
        kind=kind,
        payload=payload,
        status="pending",
        run_id=run_id,
        run_after=run_after or now,
    )
    db.add(job)
    await db.flush()
    return job


async def claim_next_job(
    db: AsyncSession,
    worker_id: str,
    now: datetime | None = None,
) -> Job | None:
    """Atomically claim the next runnable pending job using SELECT FOR UPDATE SKIP LOCKED."""
    current_time = now or datetime.now(UTC)
    stmt = (
        select(Job)
        .where(Job.status == "pending", Job.run_after <= current_time)
        .order_by(Job.run_after.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    res = await db.execute(stmt)
    job = res.scalar_one_or_none()
    if job is not None:
        job.status = "claimed"
        job.locked_by = worker_id
        job.locked_at = current_time
        job.attempts += 1
        await db.flush()
    return job


async def complete_job(
    db: AsyncSession,
    job_id: uuid.UUID,
    status: str = "done",
) -> Job | None:
    """Mark a claimed job as done or failed."""
    stmt = select(Job).where(Job.id == job_id)
    res = await db.execute(stmt)
    job = res.scalar_one_or_none()
    if job is not None:
        job.status = status
        await db.flush()
    return job


# ============================================================================
# Receipt & Ledger Repositories (Append-Only)
# ============================================================================


async def seal_receipt(
    db: AsyncSession,
    run_id: uuid.UUID,
    canonical_json: str,
    receipt_hash: str,
    sig: str,
    key_id: str,
) -> Receipt:
    """Seal and persist a work receipt.

    Updates and deletes are forbidden at the database engine level via trigger.
    """
    receipt = Receipt(
        run_id=run_id,
        canonical_json=canonical_json,
        receipt_hash=receipt_hash,
        signature=sig,
        key_id=key_id,
    )
    db.add(receipt)
    await db.flush()
    return receipt


async def get_receipt(db: AsyncSession, receipt_id: uuid.UUID) -> Receipt | None:
    """Fetch receipt by ID."""
    stmt = select(Receipt).where(Receipt.id == receipt_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def get_receipt_by_run_id(db: AsyncSession, run_id: uuid.UUID) -> Receipt | None:
    """Fetch receipt for a given run."""
    stmt = select(Receipt).where(Receipt.run_id == run_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def append_ledger(
    db: AsyncSession,
    receipt_hash: str,
    prev_hash: str,
    entry_hash: str,
) -> Ledger:
    """Append a new verified entry to the public ledger.

    Updates and deletes are forbidden at the database engine level via trigger.
    """
    entry = Ledger(
        receipt_hash=receipt_hash,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    db.add(entry)
    await db.flush()
    return entry


async def record_verification(
    db: AsyncSession,
    receipt_id: uuid.UUID,
    verdict: str,
    record: dict[str, Any],
    signature: str,
) -> Verification:
    """Record an independent verification of a receipt."""
    verif = Verification(
        receipt_id=receipt_id,
        verdict=verdict,
        record=record,
        signature=signature,
    )
    db.add(verif)
    await db.flush()
    return verif


# ============================================================================
# Artifacts and Retention
# ============================================================================


async def create_artifact(
    db: AsyncSession,
    run_id: uuid.UUID,
    attempt_idx: int,
    name: str,
    artifact_class: str,
    sha256: str,
    bytes_count: int,
    storage_ref: str,
) -> Artifact:
    """Persist an output artifact reference."""
    art = Artifact(
        run_id=run_id,
        attempt_idx=attempt_idx,
        name=name,
        artifact_class=artifact_class,
        sha256=sha256,
        bytes=bytes_count,
        storage_ref=storage_ref,
    )
    db.add(art)
    await db.flush()
    return art


async def delete_expired_artifacts(
    db: AsyncSession,
    now: datetime | None = None,
) -> int:
    """Delete expired artifacts and inputs for runs past their retention expiry.

    Crucially: NEVER touches receipts or ledger entries.
    Returns the total number of deleted artifact rows.
    """
    current_time = now or datetime.now(UTC)

    # Find expired run IDs
    expired_runs_stmt = select(Run.id).where(Run.retention_expires_at < current_time)
    expired_run_ids = list((await db.execute(expired_runs_stmt)).scalars().all())

    if not expired_run_ids:
        return 0

    # Delete artifacts for expired runs
    art_delete_stmt = (
        delete(Artifact)
        .where(Artifact.run_id.in_(expired_run_ids))
        .execution_options(synchronize_session=False)
    )
    art_result = await db.execute(art_delete_stmt)

    # Delete run inputs for expired runs
    input_delete_stmt = (
        delete(RunInput)
        .where(RunInput.run_id.in_(expired_run_ids))
        .execution_options(synchronize_session=False)
    )
    await db.execute(input_delete_stmt)

    await db.flush()
    return int(art_result.rowcount)
