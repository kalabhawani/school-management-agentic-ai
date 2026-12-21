
import hashlib
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


class ApprovalError(Exception):
    pass


class ApprovalGate:

    def __init__(self):

        self.project_root = Path(__file__).resolve().parents[3]

        self.state_directory = self.project_root / ".agent_state"

        self.state_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.database_path = (
            self.state_directory / "approvals.sqlite3"
        )

        self._initialize_database()

    @staticmethod
    def _hash_plan(plan: str) -> str:

        if not isinstance(plan, str) or not plan.strip():
            raise ApprovalError("Approved plan cannot be empty.")

        return hashlib.sha256(
            plan.encode("utf-8")
        ).hexdigest()

    def _connect(self):

        connection = sqlite3.connect(
            self.database_path,
            timeout=30,
            isolation_level=None,
        )

        connection.row_factory = sqlite3.Row

        return connection

    def _initialize_database(self):

        with self._connect() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS implementation_approvals (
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

    def create_approval(
        self,
        approved_plan: str,
        created_by: str = "orchestrator",
    ) -> dict:

        approval_id = str(uuid.uuid4())

        plan_hash = self._hash_plan(approved_plan)

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        with self._connect() as connection:

            connection.execute(
                """
                INSERT INTO implementation_approvals (
                    approval_id,
                    plan_hash,
                    status,
                    created_by,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    approval_id,
                    plan_hash,
                    "PENDING",
                    created_by,
                    created_at,
                ),
            )

        return {
            "approval_id": approval_id,
            "status": "PENDING",
            "plan_hash": plan_hash,
            "created_at": created_at,
        }

    def approve(
        self,
        approval_id: str,
        approved_by: str,
    ) -> dict:

        if not approved_by or not approved_by.strip():
            raise ApprovalError(
                "A human approver identity is required."
            )

        approved_at = datetime.now(
            timezone.utc
        ).isoformat()

        with self._connect() as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                cursor = connection.execute(
                    """
                    UPDATE implementation_approvals
                    SET
                        status = 'APPROVED',
                        approved_by = ?,
                        approved_at = ?
                    WHERE
                        approval_id = ?
                        AND status = 'PENDING'
                    """,
                    (
                        approved_by.strip(),
                        approved_at,
                        approval_id,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval not found or no longer pending."
                    )

                row = connection.execute(
                    """
                    SELECT *
                    FROM implementation_approvals
                    WHERE approval_id = ?
                    """,
                    (approval_id,),
                ).fetchone()

                connection.commit()

            except Exception:
                connection.rollback()
                raise

        return dict(row)

    def verify_approval(
        self,
        approval_id: str,
        approved_plan: str,
    ) -> dict:

        plan_hash = self._hash_plan(approved_plan)

        with self._connect() as connection:

            row = connection.execute(
                """
                SELECT *
                FROM implementation_approvals
                WHERE approval_id = ?
                """,
                (approval_id,),
            ).fetchone()

        if row is None:
            raise ApprovalError("Approval record does not exist.")

        if row["status"] != "APPROVED":
            raise ApprovalError(
                "Human approval is required before implementation."
            )

        if row["plan_hash"] != plan_hash:
            raise ApprovalError(
                "Approved plan has been modified."
            )

        return dict(row)

    def consume_approval(
        self,
        approval_id: str,
        approved_plan: str,
    ) -> dict:

        plan_hash = self._hash_plan(approved_plan)

        consumed_at = datetime.now(
            timezone.utc
        ).isoformat()

        with self._connect() as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                cursor = connection.execute(
                    """
                    UPDATE implementation_approvals
                    SET
                        status = 'CONSUMED',
                        consumed_at = ?
                    WHERE
                        approval_id = ?
                        AND plan_hash = ?
                        AND status = 'APPROVED'
                    """,
                    (
                        consumed_at,
                        approval_id,
                        plan_hash,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval is invalid, modified, or already consumed."
                    )

                row = connection.execute(
                    """
                    SELECT *
                    FROM implementation_approvals
                    WHERE approval_id = ?
                    """,
                    (approval_id,),
                ).fetchone()

                connection.commit()

            except Exception:
                connection.rollback()
                raise

        return dict(row)


approval_gate = ApprovalGate()
