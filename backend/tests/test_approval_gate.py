import sqlite3
from datetime import datetime, timezone, timedelta

import pytest

from app.agents.approval_gate import ApprovalGate, ApprovalError

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier


@pytest.fixture
def gate(tmp_path):

    approval_gate = ApprovalGate.__new__(ApprovalGate)

    approval_gate.project_root = tmp_path

    approval_gate.state_directory = tmp_path / ".agent_state"

    approval_gate.state_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    approval_gate.database_path = (
        approval_gate.state_directory / "approvals.sqlite3"
    )

    approval_gate._initialize_database()

    return approval_gate


@pytest.fixture
def approved_record(gate):

    plan = "Implement admin login API"

    approval = gate.create_approval(plan)

    approved = gate.approve(
        approval["approval_id"],
        approved_by="test_admin",
    )

    return {
        "plan": plan,
        "approval": approved,
    }


def test_create_approval_starts_as_pending(gate):

    plan = "Implement admin login API"

    result = gate.create_approval(plan)

    assert result["status"] == "PENDING"
    assert result["approval_id"]
    assert result["plan_hash"]
    assert result["created_at"]


def test_human_approval_creates_expiration(gate):

    plan = "Implement admin login API"

    approval = gate.create_approval(plan)

    result = gate.approve(
        approval["approval_id"],
        approved_by="test_admin",
    )

    assert result["status"] == "APPROVED"
    assert result["approved_by"] == "test_admin"
    assert result["expires_at"] is not None

    approved_at = datetime.fromisoformat(
        result["approved_at"]
    )

    expires_at = datetime.fromisoformat(
        result["expires_at"]
    )

    expected_expiration = approved_at + timedelta(minutes=30)

    assert expires_at == expected_expiration


def test_valid_approval_can_be_verified(
    gate,
    approved_record,
):

    result = gate.verify_approval(
        approved_record["approval"]["approval_id"],
        approved_record["plan"],
    )

    assert result["status"] == "APPROVED"


def test_expired_approval_cannot_be_verified(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]

    expired_at = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    ).isoformat()

    with gate._connect() as connection:

        connection.execute(
            """
            UPDATE implementation_approvals
            SET expires_at = ?
            WHERE approval_id = ?
            """,
            (expired_at, approval_id),
        )

    with pytest.raises(
        ApprovalError,
        match="Approval has expired",
    ):

        gate.verify_approval(
            approval_id,
            approved_record["plan"],
        )


def test_expired_approval_cannot_be_consumed(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]

    expired_at = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    ).isoformat()

    with gate._connect() as connection:

        connection.execute(
            """
            UPDATE implementation_approvals
            SET expires_at = ?
            WHERE approval_id = ?
            """,
            (expired_at, approval_id),
        )

    with pytest.raises(
        ApprovalError,
        match="Approval has expired",
    ):

        gate.consume_approval(
            approval_id,
            approved_record["plan"],
        )

    # Expired approval must not be consumed.

    with gate._connect() as connection:

        row = connection.execute(
            """
            SELECT status
            FROM implementation_approvals
            WHERE approval_id = ?
            """,
            (approval_id,),
        ).fetchone()

    assert row["status"] == "APPROVED"


def test_modified_plan_is_rejected(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]

    modified_plan = "Delete admin login API"

    with pytest.raises(
        ApprovalError,
        match="Approved plan has been modified",
    ):

        gate.verify_approval(
            approval_id,
            modified_plan,
        )


def test_pending_approval_cannot_be_consumed(gate):

    plan = "Implement admin login API"

    approval = gate.create_approval(plan)

    with pytest.raises(
        ApprovalError,
        match="Approval is invalid or already consumed",
    ):

        gate.consume_approval(
            approval["approval_id"],
            plan,
        )


def test_approval_can_only_be_consumed_once(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]

    result = gate.consume_approval(
        approval_id,
        approved_record["plan"],
    )

    assert result["status"] == "CONSUMED"

    with pytest.raises(
        ApprovalError,
        match="Approval is invalid or already consumed",
    ):

        gate.consume_approval(
            approval_id,
            approved_record["plan"],
        )


def test_empty_approver_identity_is_rejected(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    with pytest.raises(
        ApprovalError,
        match="human approver identity is required",
    ):

        gate.approve(
            approval["approval_id"],
            approved_by="   ",
        )


def test_existing_database_migrates_without_losing_records(
    tmp_path,
):

    state_directory = tmp_path / ".agent_state"

    state_directory.mkdir(parents=True)

    database_path = state_directory / "approvals.sqlite3"

    approved_at = datetime.now(
        timezone.utc
    ).isoformat()

    # Simulate the previous database schema.

    with sqlite3.connect(database_path) as connection:

        connection.execute("""
            CREATE TABLE implementation_approvals (
                approval_id TEXT PRIMARY KEY,
                plan_hash TEXT NOT NULL,
                status TEXT NOT NULL,
                created_by TEXT NOT NULL,
                approved_by TEXT,
                created_at TEXT NOT NULL,
                approved_at TEXT,
                consumed_at TEXT
            )
        """)

        connection.execute(
            """
            INSERT INTO implementation_approvals (
                approval_id,
                plan_hash,
                status,
                created_by,
                approved_by,
                created_at,
                approved_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy-approval",
                "legacy-hash",
                "APPROVED",
                "orchestrator",
                "test_admin",
                approved_at,
                approved_at,
            ),
        )

    # Initialize the updated Approval Gate.

    gate = ApprovalGate.__new__(ApprovalGate)

    gate.project_root = tmp_path
    gate.state_directory = state_directory
    gate.database_path = database_path

    gate._initialize_database()

    with gate._connect() as connection:

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(implementation_approvals)"
            ).fetchall()
        }

        row = connection.execute(
            """
            SELECT *
            FROM implementation_approvals
            WHERE approval_id = ?
            """,
            ("legacy-approval",),
        ).fetchone()

    assert "expires_at" in columns

    assert row is not None

    assert row["approval_id"] == "legacy-approval"

    assert row["plan_hash"] == "legacy-hash"

    assert row["status"] == "APPROVED"

    assert row["expires_at"] == approved_at



def test_reject_pending_approval(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    result = gate.reject(
        approval["approval_id"],
        rejected_by="test_admin",
        reason="Security requirements are incomplete.",
    )

    assert result["status"] == "REJECTED"


def test_rejected_approval_cannot_be_approved(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    gate.reject(
        approval["approval_id"],
        rejected_by="test_admin",
        reason="Rejected by reviewer.",
    )

    with pytest.raises(
        ApprovalError,
        match="Approval not found or no longer pending",
    ):

        gate.approve(
            approval["approval_id"],
            approved_by="test_admin",
        )


def test_request_changes_on_pending_approval(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    result = gate.request_changes(
        approval["approval_id"],
        requested_by="test_admin",
        feedback="Add refresh token validation.",
    )

    assert result["status"] == "CHANGES_REQUESTED"


def test_changes_requested_approval_cannot_be_approved(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    gate.request_changes(
        approval["approval_id"],
        requested_by="test_admin",
        feedback="Improve authorization checks.",
    )

    with pytest.raises(
        ApprovalError,
        match="Approval not found or no longer pending",
    ):

        gate.approve(
            approval["approval_id"],
            approved_by="test_admin",
        )


def test_rejection_requires_reason(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    with pytest.raises(
        ApprovalError,
        match="A rejection reason is required",
    ):

        gate.reject(
            approval["approval_id"],
            rejected_by="test_admin",
            reason="   ",
        )


def test_change_request_requires_feedback(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    with pytest.raises(
        ApprovalError,
        match="Change request feedback is required",
    ):

        gate.request_changes(
            approval["approval_id"],
            requested_by="test_admin",
            feedback="   ",
        )


def test_audit_history_records_approval_lifecycle(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]

    gate.consume_approval(
        approval_id,
        approved_record["plan"],
    )

    history = gate.get_audit_history(approval_id)

    event_types = [
        event["event_type"]
        for event in history
    ]

    assert event_types == [
        "CREATED",
        "APPROVED",
        "CONSUMED",
    ]


def test_audit_history_records_rejection(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    gate.reject(
        approval["approval_id"],
        rejected_by="test_admin",
        reason="Missing security requirements.",
    )

    history = gate.get_audit_history(
        approval["approval_id"]
    )

    assert history[-1]["event_type"] == "REJECTED"

    assert history[-1]["actor"] == "test_admin"

    assert history[-1]["details"] == (
        "Missing security requirements."
    )


def test_audit_history_records_change_request(gate):

    approval = gate.create_approval(
        "Implement admin login API"
    )

    gate.request_changes(
        approval["approval_id"],
        requested_by="test_admin",
        feedback="Add API authorization.",
    )

    history = gate.get_audit_history(
        approval["approval_id"]
    )

    assert history[-1]["event_type"] == "CHANGES_REQUESTED"

    assert history[-1]["details"] == "Add API authorization."


def test_unknown_approval_audit_history_is_rejected(gate):

    unknown_approval_id = "123e4567-e89b-42d3-a456-426614174000"

    with pytest.raises(
        ApprovalError,
        match="Approval record does not exist",
    ):
        gate.get_audit_history(unknown_approval_id)


def test_concurrent_consumption_allows_exactly_one_consumer(
    gate,
    approved_record,
):

    approval_id = approved_record["approval"]["approval_id"]
    plan = approved_record["plan"]

    barrier = Barrier(2)

    def consume():

        barrier.wait()

        try:
            gate.consume_approval(
                approval_id,
                plan,
            )
            return "SUCCESS"

        except ApprovalError:
            return "REJECTED"

    with ThreadPoolExecutor(max_workers=2) as executor:

        futures = [
            executor.submit(consume)
            for _ in range(2)
        ]

        results = [
            future.result(timeout=10)
            for future in futures
        ]

    assert results.count("SUCCESS") == 1
    assert results.count("REJECTED") == 1

    history = gate.get_audit_history(approval_id)

    consumed_events = [
        event
        for event in history
        if event["event_type"] == "CONSUMED"
    ]

    assert len(consumed_events) == 1

    with gate._connect() as connection:

        row = connection.execute(
            """
            SELECT status
            FROM implementation_approvals
            WHERE approval_id = ?
            """,
            (approval_id,),
        ).fetchone()

    assert row["status"] == "CONSUMED"
