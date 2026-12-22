
import hashlib
import hmac
import json
import sqlite3
import uuid

from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path


class ApprovalError(Exception):
    pass


class ApprovalGate:

    APPROVAL_EXPIRY_MINUTES = 30
    PAYLOAD_SCHEMA_VERSION = 1

    def __init__(self):

        self.project_root = Path(__file__).resolve().parents[3]

        self.state_directory = self.project_root / ".agent_state"
        self.state_directory.mkdir(parents=True, exist_ok=True)

        self.database_path = self.state_directory / "approvals.sqlite3"

        self._initialize_database()

    # --------------------------------------------------
    # TIME AND HASHING
    # --------------------------------------------------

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

    @classmethod
    def _hash_implementation_payload(cls, payload) -> str | None:
        """
        Create a deterministic hash of the complete implementation
        payload.

        The payload should eventually contain:
        - task
        - product_requirements
        - frontend_plan
        - backend_plan
        - approved_files manifest
        - authorization_version
        """

        if payload is None:
            return None

        if not isinstance(payload, dict):
            raise ApprovalError(
                "Implementation payload must be a dictionary."
            )

        try:

            cls._validate_json_value(payload)

            canonical_payload = json.dumps(
                {
                    "schema_version": cls.PAYLOAD_SCHEMA_VERSION,
                    "implementation_payload": payload,
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )

        except (TypeError, ValueError) as error:

            raise ApprovalError(
                f"Implementation payload is not valid JSON data: {error}"
            ) from error

        return hashlib.sha256(
            canonical_payload.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _hashes_match(expected, actual):

        if expected is None or actual is None:
            return expected is actual

        return hmac.compare_digest(
            expected,
            actual,
        )

    # --------------------------------------------------
    # INPUT VALIDATION
    # --------------------------------------------------

    @staticmethod
    def _validate_identity(identity, message):

        if not isinstance(identity, str) or not identity.strip():
            raise ApprovalError(message)

        identity = identity.strip()

        if len(identity) > 255:
            raise ApprovalError(
                "Identity cannot exceed 255 characters."
            )

        return identity

    @staticmethod
    def _validate_approval_id(approval_id):

        if (
            not isinstance(approval_id, str)
            or not approval_id.strip()
        ):
            raise ApprovalError(
                "A valid approval ID is required."
            )

        try:
            parsed_id = uuid.UUID(approval_id.strip())

        except (ValueError, AttributeError):

            raise ApprovalError(
                "Approval ID must be a valid UUID."
            )

        if parsed_id.version != 4:

            raise ApprovalError(
                "Approval ID must be a UUID4."
            )

        return str(parsed_id)

    @staticmethod
    def _validate_reason(value, message):

        if not isinstance(value, str) or not value.strip():
            raise ApprovalError(message)

        value = value.strip()

        if len(value) > 10000:
            raise ApprovalError(
                "Approval feedback cannot exceed 10000 characters."
            )

        return value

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

        except (ValueError, TypeError) as error:
            raise ApprovalError(
                "Approval expiration timestamp is invalid."
            ) from error

        if expiry_time.tzinfo is None:
            raise ApprovalError(
                "Approval expiration must include a timezone."
            )

        expiry_time = expiry_time.astimezone(timezone.utc)

        if datetime.now(timezone.utc) >= expiry_time:
            raise ApprovalError(
                "Approval has expired. Human approval is required again."
            )

    @staticmethod
    def _validate_json_value(value, path="payload"):

        if value is None or isinstance(value, (str, bool, int)):
            return

        if isinstance(value, float):
            import math

            if not math.isfinite(value):
                raise ApprovalError(
                    f"Invalid numeric value at {path}."
                )

            return

        if isinstance(value, list):

            for index, item in enumerate(value):
                ApprovalGate._validate_json_value(
                    item,
                    f"{path}[{index}]",
                )

            return

        if isinstance(value, dict):

            for key, item in value.items():

                if not isinstance(key, str):
                    raise ApprovalError(
                        f"Payload dictionary keys must be strings at {path}."
                    )

                ApprovalGate._validate_json_value(
                    item,
                    f"{path}.{key}",
                )

            return

        raise ApprovalError(
            f"Unsupported payload value at {path}: "
            f"{type(value).__name__}."
        )


    # --------------------------------------------------
    # DATABASE
    # --------------------------------------------------

    
    def _connect(self):
        """
        Return a connection to the current database.

        Ensure the schema exists for the current database path.
        This also handles tests that replace database_path after
        the ApprovalGate instance has been created.
        """

        self._initialize_database()

        connection = sqlite3.connect(
            self.database_path,
            timeout=30,
            isolation_level=None,
        )

        connection.row_factory = sqlite3.Row

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        return connection

    def _initialize_database(self):
        """
        Initialize or migrate the approval database.

        Uses a direct SQLite connection instead of _connect()
        to avoid recursive initialization.
        """

        self.state_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        connection = sqlite3.connect(
            self.database_path,
            timeout=30,
            isolation_level=None,
        )

        connection.row_factory = sqlite3.Row

        try:

            connection.execute("BEGIN IMMEDIATE")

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
                    expires_at TEXT,
                    payload_hash TEXT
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

            if "payload_hash" not in columns:
                connection.execute("""
                    ALTER TABLE implementation_approvals
                    ADD COLUMN payload_hash TEXT
                """)

            # Legacy approvals must not receive a fresh expiry period.
            connection.execute("""
                UPDATE implementation_approvals
                SET expires_at = approved_at
                WHERE
                    status = 'APPROVED'
                    AND expires_at IS NULL
                    AND approved_at IS NOT NULL
            """)

            # Legacy approvals without approval timestamps are invalid.
            connection.execute("""
                UPDATE implementation_approvals
                SET status = 'EXPIRED'
                WHERE
                    status = 'APPROVED'
                    AND expires_at IS NULL
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS approval_audit_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    approval_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (approval_id)
                        REFERENCES implementation_approvals(approval_id)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_approval_audit_events_approval_id
                ON approval_audit_events(approval_id)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_implementation_approvals_status
                ON implementation_approvals(status)
            """)

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()


    # --------------------------------------------------
    # AUDIT
    # --------------------------------------------------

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

    # --------------------------------------------------
    # CREATE APPROVAL
    # --------------------------------------------------

    def create_approval(
        self,
        approved_plan: str,
        created_by: str = "orchestrator",
        implementation_payload: dict | None = None,
    ) -> dict:

        created_by = self._validate_identity(
            created_by,
            "Approval creator identity is required.",
        )

        plan_hash = self._hash_plan(
            approved_plan
        )

        payload_hash = self._hash_implementation_payload(
            implementation_payload
        )

        approval_id = str(uuid.uuid4())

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
                        created_at,
                        payload_hash
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        approval_id,
                        plan_hash,
                        "PENDING",
                        created_by,
                        created_at,
                        payload_hash,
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
            "payload_hash": payload_hash,
            "created_at": created_at,
        }

    # --------------------------------------------------
    # APPROVE
    # --------------------------------------------------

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

    # --------------------------------------------------
    # REJECT
    # --------------------------------------------------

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

        reason = self._validate_reason(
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

    # --------------------------------------------------
    # REQUEST CHANGES
    # --------------------------------------------------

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

        feedback = self._validate_reason(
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

    # --------------------------------------------------
    # VERIFY APPROVAL
    # --------------------------------------------------

    def verify_approval(
        self,
        approval_id: str,
        approved_plan: str,
        implementation_payload: dict | None = None,
    ) -> dict:

        approval_id = self._validate_approval_id(
            approval_id
        )

        plan_hash = self._hash_plan(
            approved_plan
        )

        payload_hash = self._hash_implementation_payload(
            implementation_payload
        )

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

        if not self._hashes_match(
            row["plan_hash"],
            plan_hash,
        ):

            raise ApprovalError(
                "Approved plan has been modified."
            )

        if not self._hashes_match(
            row["payload_hash"],
            payload_hash,
        ):

            raise ApprovalError(
                "Implementation payload does not match the approved payload."
            )

        self._validate_expiration(row)

        return dict(row)

    # --------------------------------------------------
    # CONSUME APPROVAL
    # --------------------------------------------------

    def consume_approval(
        self,
        approval_id: str,
        approved_plan: str,
        implementation_payload: dict | None = None,
    ) -> dict:

        approval_id = self._validate_approval_id(
            approval_id
        )

        plan_hash = self._hash_plan(
            approved_plan
        )

        payload_hash = self._hash_implementation_payload(
            implementation_payload
        )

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

                if not self._hashes_match(
                    row["plan_hash"],
                    plan_hash,
                ):

                    raise ApprovalError(
                        "Approved plan has been modified."
                    )

                if not self._hashes_match(
                    row["payload_hash"],
                    payload_hash,
                ):

                    raise ApprovalError(
                        "Implementation payload does not match the approved payload."
                    )

                self._validate_expiration(row)

                consumed_at = self._now()

                # The approval transition is enforced atomically.
                # The SQL condition also checks expiration.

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
                        AND (
                            (payload_hash IS NULL AND ? IS NULL)
                            OR payload_hash = ?
                        )
                    """,
                    (
                        consumed_at,
                        approval_id,
                        plan_hash,
                        consumed_at,
                        payload_hash,
                        payload_hash,
                    ),
                )

                if cursor.rowcount != 1:

                    raise ApprovalError(
                        "Approval expired or is invalid, modified, "
                        "or already consumed."
                    )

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

    # --------------------------------------------------
    # AUDIT HISTORY
    # --------------------------------------------------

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

        return [
            dict(row)
            for row in rows
        ]


approval_gate = ApprovalGate()
