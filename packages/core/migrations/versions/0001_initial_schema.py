"""Initial schema with 15 tables and append-only triggers.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-07 19:05:00.000000

"""

# mypy: disable-error-code="no-untyped-call"

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. sessions
    op.create_table(
        "sessions",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("ip_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("runs_this_hour", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("hour_bucket", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sessions_ip_hash", "sessions", ["ip_hash"])

    # 2. api_keys
    op.create_table(
        "api_keys",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("hash", sa.Text(), nullable=False, unique=True),
        sa.Column("label", sa.Text(), nullable=True),
        sa.Column("quota_tier", sa.Text(), nullable=False, server_default=sa.text("'standard'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 3. policy_presets
    op.create_table(
        "policy_presets",
        sa.Column("name", sa.Text(), primary_key=True),
        sa.Column("limits", JSONB(), nullable=False),
        sa.Column("flags", JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
    )

    # 4. kill_switch
    op.create_table(
        "kill_switch",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("cancel_active", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_by", sa.Text(), nullable=True),
        sa.CheckConstraint("id = 1", name="ck_kill_switch_singleton"),
    )

    # 5. runs
    op.create_table(
        "runs",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("session_id", UUID(as_uuid=True), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("template", sa.Text(), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False, server_default=sa.text("'CREATED'")),
        sa.Column("policy_preset", sa.Text(), nullable=False, server_default=sa.text("'standard'")),
        sa.Column("policy_snapshot", JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tokens_in", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("tokens_out", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("llm_usd", sa.Numeric(10, 6), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "sandbox_seconds", sa.Numeric(10, 2), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_runs_session_id", "runs", ["session_id"])
    op.create_index("ix_runs_state", "runs", ["state"])
    op.create_index("ix_runs_created_at", "runs", ["created_at"])
    op.create_index("ix_runs_retention_expires_at", "runs", ["retention_expires_at"])

    # 6. run_inputs
    op.create_table(
        "run_inputs",
        sa.Column(
            "run_id",
            UUID(as_uuid=True),
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("bytes", sa.Integer(), nullable=False),
        sa.Column("profile", JSONB(), nullable=True),
        sa.Column("storage_ref", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("run_id", "name", name="pk_run_inputs"),
    )
    op.create_index("ix_run_inputs_run_id", "run_inputs", ["run_id"])

    # 7. run_events
    op.create_table(
        "run_events",
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("prev_hash", sa.Text(), nullable=False),
        sa.Column("hash", sa.Text(), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("run_id", "seq", name="pk_run_events"),
    )
    op.create_index("ix_run_events_run_id", "run_events", ["run_id"])

    # 8. run_attempts
    op.create_table(
        "run_attempts",
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("program_text", sa.Text(), nullable=False),
        sa.Column("program_sha256", sa.Text(), nullable=False),
        sa.Column("preflight", JSONB(), nullable=False),
        sa.Column("attestation", JSONB(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("usage", JSONB(), nullable=True),
        sa.PrimaryKeyConstraint("run_id", "idx", name="pk_run_attempts"),
    )

    # 9. artifacts
    op.create_table(
        "artifacts",
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=False),
        sa.Column("attempt_idx", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("class", sa.Text(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("bytes", sa.Integer(), nullable=False),
        sa.Column("storage_ref", sa.Text(), nullable=False),
        sa.CheckConstraint("class IN ('STRICT', 'VISUAL')", name="ck_artifact_class"),
        sa.PrimaryKeyConstraint("run_id", "attempt_idx", "name", name="pk_artifacts"),
    )
    op.create_index("ix_artifacts_run_id", "artifacts", ["run_id"])

    # 10. receipts
    op.create_table(
        "receipts",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column(
            "run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=False, unique=True
        ),
        sa.Column("canonical_json", sa.Text(), nullable=False),
        sa.Column("receipt_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("signature", sa.Text(), nullable=False),
        sa.Column("key_id", sa.Text(), nullable=False),
        sa.Column(
            "sealed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
    )

    # 11. verifications
    op.create_table(
        "verifications",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("receipt_id", UUID(as_uuid=True), sa.ForeignKey("receipts.id"), nullable=False),
        sa.Column("verdict", sa.Text(), nullable=False),
        sa.Column("record", JSONB(), nullable=False),
        sa.Column("signature", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("verdict IN ('MATCH', 'MISMATCH')", name="ck_verification_verdict"),
    )
    op.create_index("ix_verifications_receipt_id", "verifications", ["receipt_id"])

    # 12. ledger
    op.create_table(
        "ledger",
        sa.Column("seq", sa.BigInteger(), sa.Identity(start=1), primary_key=True),
        sa.Column("receipt_hash", sa.Text(), nullable=False),
        sa.Column("prev_hash", sa.Text(), nullable=False),
        sa.Column("entry_hash", sa.Text(), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # 13. attack_runs
    op.create_table(
        "attack_runs",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=True),
        sa.Column("suite_version", sa.Text(), nullable=False),
        sa.Column("results", JSONB(), nullable=False),
        sa.Column("contained_count", sa.Integer(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # 14. usage_meter
    op.create_table(
        "usage_meter",
        sa.Column("day", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("llm_tokens_in", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("llm_tokens_out", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("llm_usd", sa.Numeric(10, 4), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "sandbox_seconds", sa.Numeric(12, 2), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("runs_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("instance_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )

    # 15. jobs
    op.create_table(
        "jobs",
        sa.Column(
            "id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")
        ),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("locked_by", sa.Text(), nullable=True),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "run_after", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("runs.id"), nullable=True),
    )
    op.create_index("ix_jobs_kind", "jobs", ["kind"])
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_run_after", "jobs", ["run_after"])
    op.create_index("ix_jobs_run_id", "jobs", ["run_id"])

    # 16. Append-only trigger function and triggers (separated for asyncpg)
    op.execute("""
        CREATE OR REPLACE FUNCTION enforce_append_only()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'Table % is append-only: updates and deletes are prohibited.',
                TG_TABLE_NAME;
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trg_run_events_append_only
        BEFORE UPDATE OR DELETE ON run_events
        FOR EACH ROW EXECUTE FUNCTION enforce_append_only();
    """)

    op.execute("""
        CREATE TRIGGER trg_ledger_append_only
        BEFORE UPDATE OR DELETE ON ledger
        FOR EACH ROW EXECUTE FUNCTION enforce_append_only();
    """)

    op.execute("""
        CREATE TRIGGER trg_receipts_append_only
        BEFORE UPDATE OR DELETE ON receipts
        FOR EACH ROW EXECUTE FUNCTION enforce_append_only();
    """)

    # 17. Seed initial policy presets and kill_switch singleton
    policy_presets_table = sa.table(
        "policy_presets",
        sa.column("name", sa.Text),
        sa.column("limits", JSONB),
        sa.column("flags", JSONB),
        sa.column("version", sa.Integer),
    )

    standard_limits = {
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
    }
    standard_flags = {
        "require_no_unverified_claims": False,
        "high_severity_preflight_blocks": False,
        "tier": 2,
    }

    strict_limits = {
        "memory_mb": 256,
        "cpu_quota_percent": 25,
        "pids_limit": 32,
        "wall_clock_seconds": 45,
        "output_bytes_cap": 5242880,
        "artifact_count_max": 5,
        "max_attempts": 2,
        "stdout_bytes_cap": 524288,
        "stderr_bytes_cap": 262144,
        "tmpfs_mb": 64,
    }
    strict_flags = {
        "require_no_unverified_claims": True,
        "high_severity_preflight_blocks": True,
        "tier": 2,
    }

    maximum_limits = {
        "memory_mb": 256,
        "cpu_quota_percent": 25,
        "pids_limit": 32,
        "wall_clock_seconds": 45,
        "output_bytes_cap": 5242880,
        "artifact_count_max": 5,
        "max_attempts": 2,
        "stdout_bytes_cap": 524288,
        "stderr_bytes_cap": 262144,
        "tmpfs_mb": 64,
    }
    maximum_flags = {
        "require_no_unverified_claims": True,
        "high_severity_preflight_blocks": True,
        "tier": 3,
    }

    op.bulk_insert(
        policy_presets_table,
        [
            {
                "name": "standard",
                "limits": standard_limits,
                "flags": standard_flags,
                "version": 1,
            },
            {
                "name": "strict",
                "limits": strict_limits,
                "flags": strict_flags,
                "version": 1,
            },
            {
                "name": "maximum",
                "limits": maximum_limits,
                "flags": maximum_flags,
                "version": 1,
            },
        ],
    )

    kill_switch_table = sa.table(
        "kill_switch",
        sa.column("id", sa.Integer),
        sa.column("active", sa.Boolean),
        sa.column("cancel_active", sa.Boolean),
        sa.column("updated_by", sa.Text),
    )
    op.bulk_insert(
        kill_switch_table,
        [{"id": 1, "active": False, "cancel_active": False, "updated_by": "migration"}],
    )


def downgrade() -> None:
    # 1. Drop append-only triggers and function (separated for asyncpg)
    op.execute("DROP TRIGGER IF EXISTS trg_receipts_append_only ON receipts;")
    op.execute("DROP TRIGGER IF EXISTS trg_ledger_append_only ON ledger;")
    op.execute("DROP TRIGGER IF EXISTS trg_run_events_append_only ON run_events;")
    op.execute("DROP FUNCTION IF EXISTS enforce_append_only();")

    # 2. Drop tables in reverse dependency order
    op.drop_table("jobs")
    op.drop_table("usage_meter")
    op.drop_table("attack_runs")
    op.drop_table("ledger")
    op.drop_table("verifications")
    op.drop_table("receipts")
    op.drop_table("artifacts")
    op.drop_table("run_attempts")
    op.drop_table("run_events")
    op.drop_table("run_inputs")
    op.drop_table("runs")
    op.drop_table("kill_switch")
    op.drop_table("policy_presets")
    op.drop_table("api_keys")
    op.drop_table("sessions")
