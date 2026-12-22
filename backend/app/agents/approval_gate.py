
import hashlib
import sqlite3
import uuid

from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path


class ApprovalError(Exception):
    pass


class ApprovalGate:

    APPROVAL_EXPIRY_MINUTES = 30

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
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _hash_plan(plan: str) -> str:

        if not isinstance(plan, str) or not plan.strip():
            raise ApprovalError(
                "Approved plan cannot be empty."
            )

        return hashlib.sha256(
            plan.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _validate_identity(identity, message):

        if not isinstance(identity, str) or not identity.strip():
            raise ApprovalError(message)

        return identity.strip()

    @staticmethod
    def _validate_approval_id(approval_id):

        if (
            not isinstance(approval_id, str)
            or not approval_id.strip()
        ):
            raise ApprovalError(
                "A valid approval ID is required."
            )

        return approval_id.strip()

    @staticmethod
    def _validate_expiration(row):

        expires_at = row["expires_at"]

        if not expires_at:
            raise ApprovalError(
                "Approval expiration is missing."
            )

        try:
            expiry_time = datetime.fromisoformat(
                expires_at
            )

        except (ValueError, TypeError):
            raise ApprovalError(
                "Approval expiration timestamp is invalid."
            )

        if expiry_time.tzinfo is None:
            raise ApprovalError(
                "Approval expiration must include a timezone."
            )

        expiry_time = expiry_time.astimezone(timezone.utc)

        if datetime.now(timezone.utc) >= expiry_time:
            raise ApprovalError(
                "Approval has expired. Human approval is required again."
            )

    def _connect(self):

        connection = sqlite3.connect(
            self.database_path,
            timeout=30,
            isolation_level=None,
        )

        connection.row_factory = sqlite3.Row

        return connection

    def _initialize_database(self):

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS implementation_approvals (
                        approval_id TEXT PRIMARY KEY,
                        plan_hash TEXT NOT NULL,
                        status TEXT NOT NULL,
                        created_by TEXT NOT NULL,
                        approved_by TEXT,
                        created_at TEXT NOT NULL,
                        approved_at TEXT,
                        consumed_at TEXT,
                        expires_at TEXT
                    )
                """)

                columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info(implementation_approvals)"
                    ).fetchall()
                }

                if "expires_at" not in columns:

                    connection.execute("""
                        ALTER TABLE implementation_approvals
                        ADD COLUMN expires_at TEXT
                    """)

                # Legacy approvals use their original approval
                # timestamp as expiration. They never receive
                # a fresh approval validity period.

                connection.execute("""
                    UPDATE implementation_approvals
                    SET expires_at = approved_at
                    WHERE
                        status = 'APPROVED'
                        AND expires_at IS NULL
                        AND approved_at IS NOT NULL
                """)

                # Legacy approvals without an approval timestamp
                # cannot be trusted.

                connection.execute("""
                    UPDATE implementation_approvals
                    SET status = 'EXPIRED'
                    WHERE
                        status = 'APPROVED'
                        AND expires_at IS NULL
                """)

                # Separate audit table preserves existing
                # approval records and their original schema.

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS approval_audit_events (
                        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        approval_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        actor TEXT NOT NULL,
                        details TEXT,
                        created_at TEXT NOT NULL
                    )
                """)

                connection.execute("""
                    CREATE INDEX IF NOT EXISTS
                    idx_approval_audit_events_approval_id
                    ON approval_audit_events(approval_id)
                """)

                connection.commit()

            except Exception:

                connection.rollback()
                raise

    @staticmethod
    def _record_audit_event(
        connection,
        approval_id,
        event_type,
        actor,
        details=None,
    ):

        connection.execute(
            """
            INSERT INTO approval_audit_events (
                approval_id,
                event_type,
                actor,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                approval_id,
                event_type,
                actor,
                details,
                ApprovalGate._now(),
            ),
        )

    def create_approval(
        self,
        approved_plan: str,
        created_by: str = "orchestrator",
    ) -> dict:

        created_by = self._validate_identity(
            created_by,
            "Approval creator identity is required.",
        )

        approval_id = str(uuid.uuid4())

        plan_hash = self._hash_plan(approved_plan)

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                created_at = self._now()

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

                self._record_audit_event(
                    connection,
                    approval_id,
                    "CREATED",
                    created_by,
                    "Approval request created.",
                )

                connection.commit()

            except Exception:

                connection.rollback()
                raise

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

        approval_id = self._validate_approval_id(
            approval_id
        )

        approved_by = self._validate_identity(
            approved_by,
            "A human approver identity is required.",
        )

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                # Start the approval validity window only after
                # acquiring the database write lock.

                approved_at = datetime.now(timezone.utc)

                expires_at = (
                    approved_at
                    + timedelta(
                        minutes=self.APPROVAL_EXPIRY_MINUTES
                    )
                ).isoformat()

                cursor = connection.execute(
                    """
                    UPDATE implementation_approvals
                    SET
                        status = 'APPROVED',
                        approved_by = ?,
                        approved_at = ?,
                        expires_at = ?
                    WHERE
                        approval_id = ?
                        AND status = 'PENDING'
                    """,
                    (
                        approved_by,
                        approved_at.isoformat(),
                        expires_at,
                        approval_id,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval not found or no longer pending."
                    )

                self._record_audit_event(
                    connection,
                    approval_id,
                    "APPROVED",
                    approved_by,
                    "Human approved the implementation plan.",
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

    def reject(
        self,
        approval_id: str,
        rejected_by: str,
        reason: str,
    ) -> dict:

        approval_id = self._validate_approval_id(
            approval_id
        )

        rejected_by = self._validate_identity(
            rejected_by,
            "A human approver identity is required.",
        )

        reason = self._validate_identity(
            reason,
            "A rejection reason is required.",
        )

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                cursor = connection.execute(
                    """
                    UPDATE implementation_approvals
                    SET status = 'REJECTED'
                    WHERE
                        approval_id = ?
                        AND status = 'PENDING'
                    """,
                    (approval_id,),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval not found or no longer pending."
                    )

                self._record_audit_event(
                    connection,
                    approval_id,
                    "REJECTED",
                    rejected_by,
                    reason,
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

    def request_changes(
        self,
        approval_id: str,
        requested_by: str,
        feedback: str,
    ) -> dict:

        approval_id = self._validate_approval_id(
            approval_id
        )

        requested_by = self._validate_identity(
            requested_by,
            "A human reviewer identity is required.",
        )

        feedback = self._validate_identity(
            feedback,
            "Change request feedback is required.",
        )

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                cursor = connection.execute(
                    """
                    UPDATE implementation_approvals
                    SET status = 'CHANGES_REQUESTED'
                    WHERE
                        approval_id = ?
                        AND status = 'PENDING'
                    """,
                    (approval_id,),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval not found or no longer pending."
                    )

                self._record_audit_event(
                    connection,
                    approval_id,
                    "CHANGES_REQUESTED",
                    requested_by,
                    feedback,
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

        approval_id = self._validate_approval_id(
            approval_id
        )

        plan_hash = self._hash_plan(approved_plan)

        with closing(self._connect()) as connection:

            row = connection.execute(
                """
                SELECT *
                FROM implementation_approvals
                WHERE approval_id = ?
                """,
                (approval_id,),
            ).fetchone()

        if row is None:

            raise ApprovalError(
                "Approval record does not exist."
            )

        if row["status"] != "APPROVED":

            raise ApprovalError(
                "Human approval is required before implementation."
            )

        if row["plan_hash"] != plan_hash:

            raise ApprovalError(
                "Approved plan has been modified."
            )

        self._validate_expiration(row)

        return dict(row)

    def consume_approval(
        self,
        approval_id: str,
        approved_plan: str,
    ) -> dict:

        approval_id = self._validate_approval_id(
            approval_id
        )

        plan_hash = self._hash_plan(approved_plan)

        with closing(self._connect()) as connection:

            connection.execute("BEGIN IMMEDIATE")

            try:

                row = connection.execute(
                    """
                    SELECT *
                    FROM implementation_approvals
                    WHERE approval_id = ?
                    """,
                    (approval_id,),
                ).fetchone()

                if row is None:

                    raise ApprovalError(
                        "Approval record does not exist."
                    )

                if row["status"] != "APPROVED":

                    raise ApprovalError(
                        "Approval is invalid or already consumed."
                    )

                if row["plan_hash"] != plan_hash:

                    raise ApprovalError(
                        "Approved plan has been modified."
                    )

                # First perform detailed validation for clear
                # application-level error messages.

                self._validate_expiration(row)

                # Generate the consumption timestamp after
                # acquiring the database write lock.

                consumed_at = self._now()

                # Enforce expiration again in the atomic SQL
                # state transition itself.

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
                        AND expires_at IS NOT NULL
                        AND julianday(expires_at) > julianday(?)
                    """,
                    (
                        consumed_at,
                        approval_id,
                        plan_hash,
                        consumed_at,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval expired or is invalid, modified, "
                        "or already consumed."
                    )

                # Status transition and audit insertion are part
                # of the same transaction.

                self._record_audit_event(
                    connection,
                    approval_id,
                    "CONSUMED",
                    "execution_engine",
                    "Approval consumed for implementation.",
                )

                updated_row = connection.execute(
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

        return dict(updated_row)

    def get_audit_history(
        self,
        approval_id: str,
    ) -> list[dict]:

        approval_id = self._validate_approval_id(
            approval_id
        )

        with closing(self._connect()) as connection:

            approval = connection.execute(
                """
                SELECT approval_id
                FROM implementation_approvals
                WHERE approval_id = ?
                """,
                (approval_id,),
            ).fetchone()

            if approval is None:

                raise ApprovalError(
                    "Approval record does not exist."
                )

            rows = connection.execute(
                """
                SELECT
                    event_id,
                    approval_id,
                    event_type,
                    actor,
                    details,
                    created_at
                FROM approval_audit_events
                WHERE approval_id = ?
                ORDER BY event_id ASC
                """,
                (approval_id,),
            ).fetchall()

        return [dict(row) for row in rows]


approval_gate = ApprovalGate()
