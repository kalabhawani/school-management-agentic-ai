
import hashlib
import os
import shutil
import stat
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, Field, ValidationError

from app.agents.approval_gate import (
    ApprovalError,
    approval_gate,
)
from app.agents.coding_agent import (
    AUTHORIZATION_VERSION,
    ApprovedFileManifest,
    CodingAgentResponse,
)

# --------------------------------------------------
# EXECUTION RESULT
# --------------------------------------------------

class ExecutionResult(BaseModel):

    status: str

    summary: str

    files_created: list[str] = Field(default_factory=list)

    files_replaced: list[str] = Field(default_factory=list)

    backups_created: list[str] = Field(default_factory=list)

    errors: list[str] = Field(default_factory=list)


# --------------------------------------------------
# EXECUTION ENGINE
# --------------------------------------------------

class ExecutionEngine:

    def __init__(self):

        self.project_root = Path(__file__).resolve().parents[3]

        self.backup_root = self.project_root / ".agent_backups"

        self.max_file_size = 1024 * 1024

        self.max_batch_size = 5 * 1024 * 1024

        # Keep this list consistent with CodingAgent.

        self.protected_files = {
            "frontend/src/lib/api.ts",
            "frontend/src/services/auth.service.ts",
            "frontend/middleware.ts",
            "frontend/proxy.ts",
            "frontend/src/middleware.ts",
            "frontend/src/proxy.ts",
        }

        self.protected_directories = {
            ".git",
            ".next",
            "node_modules",
            ".venv",
            "__pycache__",
        }

        self.execution_lock = threading.Lock()

        # Track files successfully written by this execution.

        self._written_identities = {}

        # Track original file identities before replacement.

        self._original_identities = {}

        # Track SHA-256 hashes of verified backups.

        self._backup_hashes = {}

    # --------------------------------------------------
    # PATH VALIDATION
    # --------------------------------------------------

    def validate_path(self, relative_path: str) -> Path:

        if (
            not isinstance(relative_path, str)
            or not relative_path
            or relative_path != relative_path.strip()
        ):
            raise ValueError("Empty or invalid file path is forbidden")

        if "\\" in relative_path or "\x00" in relative_path:
            raise ValueError("Invalid path characters")

        path = PurePosixPath(relative_path)

        if path.is_absolute() or not path.parts:
            raise ValueError("Absolute or empty paths are forbidden")

        if ".." in relative_path.split("/"):
            raise ValueError("Path traversal is forbidden")

        if path.as_posix() != relative_path:
            raise ValueError("Non-canonical file path")

        if len(path.parts) < 2 or path.parts[0] != "frontend":
            raise ValueError(
                "Execution Engine supports frontend files only"
            )

        for part in path.parts:

            name = part.casefold()

            if name in self.protected_directories:
                raise ValueError("Protected directory")

            if name == ".env" or name.startswith(".env."):
                raise ValueError(
                    "Sensitive environment file forbidden"
                )

            if name.endswith((".pem", ".key", ".p12")):
                raise ValueError(
                    "Sensitive file type is forbidden"
                )

        normalized = path.as_posix().casefold()

        protected = {
            item.casefold()
            for item in self.protected_files
        }

        if normalized in protected:
            raise ValueError("Protected authentication file")

        root = self.project_root.resolve()

        target = root.joinpath(*path.parts)

        resolved = target.resolve(strict=False)

        try:

            resolved.relative_to(root)

        except ValueError as error:

            raise ValueError(
                "File path escapes project root"
            ) from error

        # Reject symlinks in every existing path component.

        current = root

        for part in path.parts:

            current = current / part

            if current.is_symlink():
                raise ValueError("Symlinks are forbidden")

        return target

    # --------------------------------------------------
    # FILE IDENTITY
    # --------------------------------------------------

    @staticmethod
    def file_identity(path: Path):

        info = path.lstat()

        if not stat.S_ISREG(info.st_mode):
            raise ValueError(
                "Target is not a regular file"
            )

        return (
            info.st_dev,
            info.st_ino,
        )

    # --------------------------------------------------
    # FILE HASH
    # --------------------------------------------------

    @staticmethod
    def file_hash(path: Path) -> str:

        info = path.lstat()

        if not stat.S_ISREG(info.st_mode):
            raise ValueError(
                "Cannot hash a non-regular file"
            )

        flags = os.O_RDONLY

        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW

        descriptor = os.open(path, flags)

        try:

            opened_info = os.fstat(descriptor)

            if not stat.S_ISREG(opened_info.st_mode):
                raise ValueError(
                    "Opened file is not a regular file"
                )

            if (
                opened_info.st_dev != info.st_dev
                or opened_info.st_ino != info.st_ino
            ):
                raise ValueError(
                    "File changed while opening for hashing"
                )

            digest = hashlib.sha256()

            with os.fdopen(descriptor, "rb") as file:

                descriptor = -1

                for chunk in iter(
                    lambda: file.read(64 * 1024),
                    b"",
                ):
                    digest.update(chunk)

            return digest.hexdigest()

        finally:

            if descriptor >= 0:
                os.close(descriptor)

    # --------------------------------------------------
    # FILE VALIDATION
    # --------------------------------------------------

    def validate_generated_files(self, response):

        if not response.files:
            raise ValueError(
                "Implementation batch cannot be empty."
            )

        validated_files = []

        seen_paths = set()

        total_size = 0

        for generated_file in response.files:

            try:

                if not isinstance(generated_file.path, str):
                    raise TypeError("File path must be a string")

                normalized = generated_file.path.casefold()

                if normalized in seen_paths:
                    raise ValueError("Duplicate file path")

                seen_paths.add(normalized)

                target = self.validate_path(
                    generated_file.path
                )

                if not isinstance(generated_file.content, str):
                    raise TypeError(
                        "File content must be a string"
                    )

                file_size = len(
                    generated_file.content.encode("utf-8")
                )

                if file_size > self.max_file_size:
                    raise ValueError(
                        "File exceeds 1 MB limit"
                    )

                total_size += file_size

                if total_size > self.max_batch_size:
                    raise ValueError(
                        "Generated batch exceeds 5 MB limit"
                    )

                if generated_file.action == "create":

                    if target.exists() or target.is_symlink():
                        raise ValueError(
                            "Create rejected: file already exists"
                        )

                elif generated_file.action == "replace":

                    if target.is_symlink() or not target.is_file():
                        raise ValueError(
                            "Replace rejected: target is not a regular file"
                        )

                    self.file_identity(target)

                else:

                    raise ValueError(
                        "Unsupported file action"
                    )

                validated_files.append(
                    (generated_file, target)
                )

            except (ValueError, TypeError, OSError, UnicodeError) as error:

                raise ValueError(
                    f"{generated_file.path}: {error}"
                ) from error

        return validated_files

    # --------------------------------------------------
    # BACKUP ROOT VALIDATION
    # --------------------------------------------------

    def validate_backup_root(self):

        root = self.project_root.resolve()

        current = root

        try:

            relative_backup = self.backup_root.relative_to(root)

        except ValueError as error:

            raise ValueError(
                "Backup directory must remain inside project root"
            ) from error

        for part in relative_backup.parts:

            current = current / part

            if current.is_symlink():
                raise ValueError(
                    "Backup directory cannot contain symlinks"
                )

            if current.exists() and not current.is_dir():
                raise ValueError(
                    "Backup path is not a directory"
                )

        resolved = self.backup_root.resolve(strict=False)

        try:

            resolved.relative_to(root)

        except ValueError as error:

            raise ValueError(
                "Backup directory escapes project root"
            ) from error

    # --------------------------------------------------
    # BACKUP
    # --------------------------------------------------

    def create_backup(self, target: Path) -> Path:

        relative_path = target.relative_to(
            self.project_root
        )

        validated_target = self.validate_path(
            relative_path.as_posix()
        )

        if (
            validated_target.is_symlink()
            or not validated_target.is_file()
        ):
            raise ValueError(
                "Backup target is no longer a regular file"
            )

        original_identity = self.file_identity(
            validated_target
        )

        original_hash = self.file_hash(
            validated_target
        )

        self.validate_backup_root()

        timestamp = datetime.now(
            UTC
        ).strftime("%Y%m%d_%H%M%S_%f")

        backup_directory = self.backup_root / timestamp

        backup_created = False

        try:

            backup_directory.mkdir(
                parents=True,
                exist_ok=False,
            )

            backup_created = True

            self.validate_backup_root()

            backup_file = backup_directory / relative_path

            backup_file.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            self.validate_path(
                relative_path.as_posix()
            )

            if self.file_identity(
                validated_target
            ) != original_identity:

                raise ValueError(
                    "Backup target changed during preparation"
                )

            shutil.copy2(
                validated_target,
                backup_file,
            )

            backup_hash = self.file_hash(
                backup_file
            )

            if backup_hash != original_hash:

                raise ValueError(
                    "Backup integrity verification failed"
                )

            if self.file_identity(
                validated_target
            ) != original_identity:

                raise ValueError(
                    "Backup source identity changed"
                )

            if self.file_hash(
                validated_target
            ) != original_hash:

                raise ValueError(
                    "Backup source content changed"
                )

            self._backup_hashes[backup_file] = backup_hash

            self._original_identities[target] = original_identity

            return backup_file

        except Exception:

            # Catch all failures so partially created backups
            # are cleaned up before the original error is raised.

            if backup_created:

                try:

                    self.validate_backup_root()

                    if (
                        backup_directory.exists()
                        and not backup_directory.is_symlink()
                    ):

                        resolved = backup_directory.resolve(
                            strict=True
                        )

                        resolved.relative_to(
                            self.backup_root.resolve(
                                strict=True
                            )
                        )

                        shutil.rmtree(
                            backup_directory
                        )

                except (OSError, ValueError):
                    pass

            raise

    # --------------------------------------------------
    # BACKUP CLEANUP
    # --------------------------------------------------

    def cleanup_backups(self, backups):

        try:

            self.validate_backup_root()

            backup_root = self.backup_root.resolve(
                strict=True
            )

        except (OSError, ValueError):
            return

        directories = set()

        for backup in backups.values():

            if backup is None:
                continue

            try:

                relative_path = backup.relative_to(
                    self.backup_root
                )

                if not relative_path.parts:
                    continue

                directory = (
                    self.backup_root /
                    relative_path.parts[0]
                )

                directories.add(directory)

            except ValueError:
                continue

        for directory in directories:

            try:

                if directory.is_symlink():
                    continue

                resolved = directory.resolve(
                    strict=True
                )

                resolved.relative_to(
                    backup_root
                )

                if resolved.parent != backup_root:
                    continue

                if directory.is_dir():
                    shutil.rmtree(directory)

            except (OSError, ValueError):
                continue

        for backup in list(self._backup_hashes):

            if not backup.exists():
                self._backup_hashes.pop(
                    backup,
                    None,
                )

    # --------------------------------------------------
    # FILE WRITING
    # --------------------------------------------------

    def write_file(
        self,
        target: Path,
        content: str,
        action: str,
    ):

        relative_path = target.relative_to(
            self.project_root
        ).as_posix()

        validated_target = self.validate_path(
            relative_path
        )

        if validated_target != target:
            raise ValueError(
                "Validated target does not match requested target"
            )

        if action not in {"create", "replace"}:
            raise ValueError("Unsupported file action")

        expected_original_identity = self._original_identities.get(
            target
        )

        if action == "create":

            if target.exists() or target.is_symlink():
                raise ValueError(
                    "Create rejected: file already exists"
                )

        else:

            if target.is_symlink() or not target.is_file():
                raise ValueError(
                    "Replacement target is no longer a regular file"
                )

            current_identity = self.file_identity(target)

            if (
                expected_original_identity is not None
                and current_identity != expected_original_identity
            ):
                raise ValueError(
                    "Replacement target changed after backup creation"
                )

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.validate_path(relative_path)

        if action == "create":

            if target.exists() or target.is_symlink():
                raise ValueError(
                    "Create rejected: target appeared during execution"
                )

        else:

            if target.is_symlink() or not target.is_file():
                raise ValueError(
                    "Replacement target changed during execution"
                )

            if (
                expected_original_identity is not None
                and self.file_identity(target) != expected_original_identity
            ):
                raise ValueError(
                    "Replacement target identity changed during execution"
                )

        temp_file = target.with_name(
            f".{target.name}.{uuid.uuid4().hex}.tmp"
        )

        try:

            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL

            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW

            descriptor = os.open(
                temp_file,
                flags,
                0o600,
            )

            with os.fdopen(
                descriptor,
                "w",
                encoding="utf-8",
            ) as file:

                file.write(content)

                file.flush()

                os.fsync(file.fileno())

            self.validate_path(relative_path)

            # Record the temporary file identity before the atomic
            # filesystem operation. This allows rollback to identify
            # our file even if a later step raises an exception.

            new_identity = self.file_identity(temp_file)

            self._written_identities[target] = new_identity

            if action == "create":

                os.link(
                    temp_file,
                    target,
                    follow_symlinks=False,
                )

            elif action == "replace":

                if target.is_symlink() or not target.is_file():
                    raise ValueError(
                        "Replacement target is no longer a regular file"
                    )

                if (
                    expected_original_identity is not None
                    and self.file_identity(target) != expected_original_identity
                ):
                    raise ValueError(
                        "Replacement target changed immediately before replacement"
                    )

                os.replace(
                    temp_file,
                    target,
                )

            if self.file_identity(target) != new_identity:
                raise ValueError(
                    "Written file identity verification failed"
                )

            return new_identity

        finally:

            if temp_file.exists():
                temp_file.unlink()

    # --------------------------------------------------
    # ROLLBACK
    # --------------------------------------------------

    def rollback(
        self,
        completed_files,
        backups,
    ):

        rollback_errors = []

        for generated_file, target, created_identity in reversed(
            completed_files
        ):

            try:

                if created_identity is None:

                    created_identity = self._written_identities.get(
                        target
                    )

                if created_identity is None:
                    continue

                relative_path = target.relative_to(
                    self.project_root
                ).as_posix()

                self.validate_path(relative_path)

                backup = backups.get(target)

                if backup is not None:

                    self.validate_backup_root()

                    if backup.is_symlink() or not backup.is_file():
                        raise ValueError(
                            "Backup is missing or invalid"
                        )

                    expected_hash = self._backup_hashes.get(
                        backup
                    )

                    if expected_hash is None:
                        raise ValueError(
                            "Backup integrity record is missing"
                        )

                    actual_hash = self.file_hash(backup)

                    if actual_hash != expected_hash:
                        raise ValueError(
                            "Backup integrity verification failed during rollback"
                        )

                    current_identity = self.file_identity(target)

                    original_identity = self._original_identities.get(
                        target
                    )

                    # If the original file is still present, the
                    # replacement operation did not take effect.

                    if current_identity == original_identity:
                        continue

                    if current_identity != created_identity:
                        raise ValueError(
                            "Target changed after execution; refusing rollback"
                        )

                    restore_temp = target.with_name(
                        f".{target.name}.{uuid.uuid4().hex}.restore"
                    )

                    try:

                        flags = (
                            os.O_WRONLY |
                            os.O_CREAT |
                            os.O_EXCL
                        )

                        if hasattr(os, "O_NOFOLLOW"):
                            flags |= os.O_NOFOLLOW

                        descriptor = os.open(
                            restore_temp,
                            flags,
                            0o600,
                        )

                        with os.fdopen(
                            descriptor,
                            "wb",
                        ) as output:

                            with open(backup, "rb") as source:

                                shutil.copyfileobj(
                                    source,
                                    output,
                                )

                            output.flush()

                            os.fsync(output.fileno())

                        if self.file_hash(restore_temp) != expected_hash:
                            raise ValueError(
                                "Restored temporary file failed integrity verification"
                            )

                        # Preserve the original file metadata,
                        # including permissions and timestamps.

                        shutil.copystat(
                            backup,
                            restore_temp,
                            follow_symlinks=False,
                        )

                        self.validate_path(relative_path)

                        if self.file_identity(target) != created_identity:
                            raise ValueError(
                                "Target changed during rollback"
                            )

                        os.replace(
                            restore_temp,
                            target,
                        )

                    finally:

                        if restore_temp.exists():
                            restore_temp.unlink()

                elif generated_file.action == "create":

                    if not target.exists() and not target.is_symlink():
                        continue

                    if target.is_symlink():
                        raise ValueError(
                            "Refusing to delete symlink during rollback"
                        )

                    if self.file_identity(target) != created_identity:
                        raise ValueError(
                            "Created file changed; refusing rollback deletion"
                        )

                    target.unlink()

            except Exception as error:  # noqa: BLE001

                # Rollback must continue even if one file restoration fails.
                # Record the failure and attempt to restore remaining files.

                rollback_errors.append(
                    f"{target}: rollback failed: {error}"
                )

        return rollback_errors

    # --------------------------------------------------
    # EXECUTION
    # --------------------------------------------------

    def execute(
        self,
        generated_response: dict,
        approval_id: str,
        approved_plan: str,
    ) -> dict:

        result = ExecutionResult(
            status="pending",
            summary="Validating generated files.",
        )

        if not self.execution_lock.acquire(blocking=False):

            result.status = "rejected"

            result.summary = (
                "Another execution is currently running."
            )

            result.errors.append(
                "Execution lock is unavailable."
            )

            return result.model_dump()

        try:

            return self._execute_locked(
                generated_response=generated_response,
                approval_id=approval_id,
                approved_plan=approved_plan,
                result=result,
            )

        finally:

            self.execution_lock.release()

    # --------------------------------------------------
    # LOCKED EXECUTION
    # --------------------------------------------------

    def _execute_locked(
        self,
        generated_response: dict,
        approval_id: str,
        approved_plan: str,
        result: ExecutionResult,
    ) -> dict:

        # STEP 1: Validate response structure.

        if not isinstance(generated_response, dict):
            result.status = "rejected"
            result.summary = "Invalid generated response."
            result.errors.append(
                "Generated response must be a dictionary."
            )
            return result.model_dump()

        if any(not isinstance(key, str) for key in generated_response):
            result.status = "rejected"
            result.summary = "Invalid generated response."
            result.errors.append(
                "Generated response contains invalid field names."
            )
            return result.model_dump()

        if generated_response.get("approval_id") != approval_id:
            result.status = "rejected"
            result.summary = "Approval ID mismatch."
            result.errors.append(
                "Response approval ID does not match the supplied approval ID."
            )
            return result.model_dump()

        if generated_response.get("approval_verified") is not True:
            result.status = "rejected"
            result.summary = "Invalid approval verification."
            result.errors.append(
                "Approval verification must be exactly True."
            )
            return result.model_dump()

        allowed_fields = {
            "summary",
            "files",
            "test_plan",
            "assumptions",
            "approval_id",
            "approval_verified",
            "implementation_payload",
            "authorization_version",
        }

        unexpected_fields = set(generated_response) - allowed_fields

        if unexpected_fields:
            result.status = "rejected"
            result.summary = "Invalid generated response."
            result.errors.append(
                "Unexpected response fields: "
                + ", ".join(sorted(unexpected_fields))
            )
            return result.model_dump()

        # STEP 2: Validate approval identity.

        response_approval_id = generated_response.get("approval_id")

        if (
            not isinstance(response_approval_id, str)
            or response_approval_id != approval_id
        ):
            result.status = "rejected"
            result.summary = "Approval identity mismatch."
            result.errors.append(
                "Generated response approval ID does not match execution approval."
            )
            return result.model_dump()

        # STEP 3: Validate authorization version.

        if (
            type(generated_response.get("authorization_version")) is not int
            or generated_response["authorization_version"]
            != AUTHORIZATION_VERSION
        ):
            result.status = "rejected"
            result.summary = "Invalid authorization version."
            result.errors.append(
                "Unsupported implementation authorization version."
            )
            return result.model_dump()

        # STEP 4: Validate implementation payload.

        implementation_payload = generated_response.get(
            "implementation_payload"
        )

        if not isinstance(implementation_payload, dict):
            result.status = "rejected"
            result.summary = "Missing implementation authorization."
            result.errors.append(
                "Implementation payload must be a dictionary."
            )
            return result.model_dump()

        expected_payload_fields = {
            "authorization_version",
            "task",
            "product_requirements",
            "frontend_plan",
            "backend_plan",
            "approved_files",
        }

        if set(implementation_payload) != expected_payload_fields:
            result.status = "rejected"
            result.summary = "Invalid implementation authorization."
            result.errors.append(
                "Implementation payload has missing or unexpected fields."
            )
            return result.model_dump()

        if (
            type(implementation_payload["authorization_version"]) is not int
            or implementation_payload["authorization_version"]
            != AUTHORIZATION_VERSION
        ):
            result.status = "rejected"
            result.summary = "Invalid implementation authorization."
            result.errors.append(
                "Implementation payload authorization version is invalid."
            )
            return result.model_dump()

        payload_limits = {
            "task": 20_000,
            "product_requirements": 20_000,
            "frontend_plan": 20_000,
            "backend_plan": 20_000,
        }

        for field, maximum_length in payload_limits.items():

            value = implementation_payload[field]

            if not isinstance(value, str):
                result.status = "rejected"
                result.summary = "Invalid implementation authorization."
                result.errors.append(
                    f"Invalid implementation payload field: {field}"
                )
                return result.model_dump()

            if len(value) > maximum_length:
                result.status = "rejected"
                result.summary = "Invalid implementation authorization."
                result.errors.append(
                    f"Implementation payload field exceeds limit: {field}"
                )
                return result.model_dump()

            if field != "backend_plan" and not value.strip():
                result.status = "rejected"
                result.summary = "Invalid implementation authorization."
                result.errors.append(
                    f"Implementation payload field cannot be empty: {field}"
                )
                return result.model_dump()

        try:

            approved_manifest = ApprovedFileManifest(
                files=implementation_payload["approved_files"]
            )

        except ValidationError as error:

            result.status = "rejected"
            result.summary = "Invalid approved file manifest."
            result.errors.append(str(error))
            return result.model_dump()

        # STEP 5: Validate CodingAgent response.

        response_payload = {
            key: generated_response[key]
            for key in (
                "summary",
                "files",
                "test_plan",
                "assumptions",
            )
            if key in generated_response
        }

        try:

            response = CodingAgentResponse.model_validate(
                response_payload
            )

        except ValidationError as error:

            result.status = "rejected"
            result.summary = "Invalid generated response."
            result.errors = [
                f"{item['loc']}: {item['msg']}"
                for item in error.errors()
            ]
            return result.model_dump()

        result.summary = response.summary

        # STEP 6: Ensure generated files exactly match approval.

        approved_files = {
            item.path.casefold(): item
            for item in approved_manifest.files
        }

        generated_files = {
            item.path.casefold(): item
            for item in response.files
        }

        if set(approved_files) != set(generated_files):
            result.status = "rejected"
            result.summary = "Approved file manifest mismatch."
            result.errors.append(
                "Generated files do not exactly match the approved manifest."
            )
            return result.model_dump()

        for path, generated_file in generated_files.items():

            approved_file = approved_files[path]

            if generated_file.action != approved_file.action:
                result.status = "rejected"
                result.summary = "Approved file action mismatch."
                result.errors.append(
                    f"Unapproved file action: {generated_file.path}"
                )
                return result.model_dump()

        # STEP 7: Validate filesystem targets.

        try:

            validated_files = self.validate_generated_files(response)

        except ValueError as error:

            result.status = "rejected"
            result.summary = (
                "Execution rejected. File validation failed."
            )
            result.errors.append(str(error))
            return result.model_dump()

        # STEP 8: Verify approval against the complete payload.

        try:

            approval_gate.verify_approval(
                approval_id=approval_id,
                approved_plan=approved_plan,
                implementation_payload=implementation_payload,
            )

        except ApprovalError as error:

            result.status = "rejected"
            result.summary = (
                "Human approval verification failed."
            )
            result.errors.append(str(error))
            return result.model_dump()

        # STEP 9: Reset execution tracking.

        backups = {}

        self._written_identities = {}

        self._original_identities = {}

        self._backup_hashes = {}

        # Record that new files had no original identity.

        for generated_file, target in validated_files:

            if generated_file.action == "create":
                self._original_identities[target] = None

        # STEP 10: Create backups before consuming approval.

        try:

            for generated_file, target in validated_files:

                if generated_file.action == "replace":

                    backup = self.create_backup(target)

                    backups[target] = backup

                    result.backups_created.append(
                        str(
                            backup.relative_to(
                                self.project_root
                            )
                        )
                    )

                else:

                    backups[target] = None

        except Exception as error:  # noqa: BLE001

            self.cleanup_backups(backups)

            result.status = "rejected"

            result.errors.append(
                f"Backup creation failed: {error}"
            )

            result.summary = (
                "Execution rejected because backups could not be created."
            )

            return result.model_dump()

        # STEP 11: Consume the same approval and payload.
        #
        # Approval is intentionally one-time. If execution fails
        # afterward, rollback does not restore the approval status.

        try:

            approval_gate.consume_approval(
                approval_id=approval_id,
                approved_plan=approved_plan,
                implementation_payload=implementation_payload,
            )

        except ApprovalError as error:

            self.cleanup_backups(backups)

            result.status = "rejected"

            result.errors.append(str(error))

            result.summary = (
                "Execution rejected. Approval was unavailable."
            )

            return result.model_dump()

        # STEP 12: Execute approved files.

        completed_files = []

        try:

            for generated_file, target in validated_files:

                completed_files.append(
                    (
                        generated_file,
                        target,
                        None,
                    )
                )

                identity = self.write_file(
                    target=target,
                    content=generated_file.content,
                    action=generated_file.action,
                )

                completed_files[-1] = (
                    generated_file,
                    target,
                    identity,
                )

                if generated_file.action == "create":

                    result.files_created.append(
                        generated_file.path
                    )

                else:

                    result.files_replaced.append(
                        generated_file.path
                    )

            result.status = "success"

            result.summary = (
                "All approved frontend files were written successfully."
            )

        except Exception as error:  # noqa: BLE001

            # Any execution failure must trigger rollback,
            # including unexpected filesystem or runtime errors.

            result.errors.append(
                f"Execution failed: {error}"
            )

            # STEP 13: Roll back completed operations.

            rollback_errors = self.rollback(
                completed_files,
                backups,
            )

            result.errors.extend(rollback_errors)

            result.files_created.clear()

            result.files_replaced.clear()

            if rollback_errors:

                result.status = "partial_failure"

                result.summary = (
                    "Execution failed and rollback was incomplete. "
                    "Manual inspection is required."
                )

            else:

                result.status = "rolled_back"

                result.summary = (
                    "Execution failed. File changes were rolled back."
                )

        return result.model_dump()


# --------------------------------------------------
# SINGLETON INSTANCE
# --------------------------------------------------

execution_engine = ExecutionEngine()
