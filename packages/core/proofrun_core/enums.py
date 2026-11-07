"""Domain enums for ProofRun.

Values must match 01-CONTRACTS.md §2 and §3 exactly.
These are plain string enums so they serialize to/from JSON as strings.
"""

from __future__ import annotations

import enum


class RunState(str, enum.Enum):
    """All valid states in the run state machine (01-CONTRACTS.md §3)."""

    CREATED = "CREATED"
    INGESTED = "INGESTED"
    PLANNING = "PLANNING"
    CODING = "CODING"
    PREFLIGHT = "PREFLIGHT"
    QUEUED_EXEC = "QUEUED_EXEC"
    EXECUTING = "EXECUTING"
    RETRYING = "RETRYING"
    EXPLAINING = "EXPLAINING"
    CLAIM_CHECK = "CLAIM_CHECK"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    SEALING = "SEALING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"
    CANCELED = "CANCELED"
    BLOCKED = "BLOCKED"
    EXPIRED = "EXPIRED"

    @classmethod
    def terminal_states(cls) -> frozenset[RunState]:
        return frozenset({cls.COMPLETE, cls.FAILED, cls.CANCELED, cls.BLOCKED, cls.EXPIRED})

    def is_terminal(self) -> bool:
        return self in self.terminal_states()


class EventKind(str, enum.Enum):
    """Event kind values for run_events rows (01-CONTRACTS.md §2)."""

    RUN_STATE_CHANGED = "run.state_changed"
    RUN_PLANNING_START = "run.planning_start"
    RUN_PLANNING_DONE = "run.planning_done"
    RUN_CODING_START = "run.coding_start"
    RUN_CODING_DONE = "run.coding_done"
    RUN_PREFLIGHT_DONE = "run.preflight_done"
    RUN_EXEC_START = "run.exec_start"
    RUN_EXEC_PROGRESS = "run.exec_progress"
    RUN_EXEC_DONE = "run.exec_done"
    RUN_EXEC_FAILED = "run.exec_failed"
    RUN_RETRYING = "run.retrying"
    RUN_EXPLAINING_START = "run.explaining_start"
    RUN_EXPLAINING_DONE = "run.explaining_done"
    RUN_CLAIM_CHECK_DONE = "run.claim_check_done"
    RUN_AWAITING_APPROVAL = "run.awaiting_approval"
    RUN_APPROVED = "run.approved"
    RUN_SEALING = "run.sealing"
    RUN_COMPLETE = "run.complete"
    RUN_FAILED = "run.failed"
    RUN_CANCELED = "run.canceled"
    RUN_BLOCKED = "run.blocked"
    REDTEAM_ATTACK_START = "redteam.attack_start"
    REDTEAM_ATTACK_DONE = "redteam.attack_done"
    REDTEAM_SUITE_COMPLETE = "redteam.suite_complete"
    CONTAINMENT_BLOCKED = "containment.blocked"
    CONTAINMENT_OOM = "containment.oom"
    CONTAINMENT_TIMEOUT = "containment.timeout"
    CONTAINMENT_TEARDOWN_CONFIRMED = "containment.teardown_confirmed"
    INJECTION_FLAG_FOUND = "injection.flag_found"
    QUOTA_EXCEEDED = "quota.exceeded"
    BUDGET_EXCEEDED = "budget.exceeded"


class PolicyPreset(str, enum.Enum):
    """Policy preset names (01-CONTRACTS.md §4)."""

    STANDARD = "standard"
    STRICT = "strict"
    MAXIMUM = "maximum"


class Verdict(str, enum.Enum):
    """Claim verification verdict (01-CONTRACTS.md §1)."""

    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    UNSUPPORTED = "UNSUPPORTED"


class JobStatus(str, enum.Enum):
    """Status values for the jobs queue table."""

    PENDING = "pending"
    CLAIMED = "claimed"
    DONE = "done"
    FAILED = "failed"


class AttemptStatus(str, enum.Enum):
    """Status values for run_attempts rows."""

    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class ArtifactClass(str, enum.Enum):
    """Output artifact classification."""

    STRICT = "STRICT"
    VISUAL = "VISUAL"


class VerificationVerdict(str, enum.Enum):
    """Receipt re-verification result."""

    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
