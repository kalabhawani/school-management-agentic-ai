import sqlite3
from datetime import datetime, timezone, timedelta

import pytest

from app.agents.approval_gate import ApprovalGate, ApprovalError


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