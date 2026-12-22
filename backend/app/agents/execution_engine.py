import os
import shutil
import threading
import uuid

from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, Field, ValidationError

from app.agents.coding_agent import CodingAgentResponse
from app.agents.approval_gate import (
    approval_gate,
    ApprovalError,
)


class ExecutionResult(BaseModel):

    status: str

    summary: str

    files_created: list[str] = Field(default_factory=list)

    files_replaced: list[str] = Field(default_factory=list)

    backups_created: list[str] = Field(default_factory=list)

    errors: list[str] = Field(default_factory=list)


class ExecutionEngine:

    def __init__(self):

        self.project_root = Path(__file__).resolve().parents[3]

        self.backup_root = self.project_root / ".agent_backups"

        self.max_file_size = 1024 * 1024

        self.max_batch_size = 5 * 1024 * 1024

        self.protected_files = {
            "frontend/src/lib/api.ts",
            "frontend/src/services/auth.service.ts",
        }

        self.protected_directories = {
            ".git",
            ".next",
            "node_modules",
            ".venv",
            "__pycache__",
        }

        self.execution_lock = threading.Lock()

    # --------------------------------------------------
    # PATH VALIDATION
    # --------------------------------------------------

    def validate_path(self, relative_path: str) -> Path:

        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError("Empty or invalid file path is forbidden")

        if "\\" in relative_path or "\x00" in relative_path:
            raise ValueError("Invalid path characters")

        path = PurePosixPath(relative_path)

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        if ".." in path.parts:
            raise ValueError("Path traversal is forbidden")

        if not path.parts or path.parts[0].casefold() != "frontend":
            raise ValueError(
                "Execution Engine supports frontend files only"
            )

        for part in path.parts:

            name = part.casefold()

            if name in self.protected_directories:
                raise ValueError("Protected directory")

            if name == ".env" or name.startswith(".env."):
                raise ValueError("Sensitive environment file forbidden")

            if name.endswith((".pem", ".key", ".p12")):
                raise ValueError("Sensitive file type is forbidden")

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

        # Reject existing symlinks in the path.

        current = root

        for part in path.parts:

            current = current / part

            if current.is_symlink():
                raise ValueError("Symlinks are forbidden")

        return target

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

                    raise ValueError("Invalid file path")

                normalized = PurePosixPath(
                    generated_file.path
                ).as_posix().casefold()

                if normalized in seen_paths:

                    raise ValueError(
                        "Duplicate file path"
                    )

                seen_paths.add(normalized)

                target = self.validate_path(
                    generated_file.path
                )

                if not isinstance(generated_file.content, str):

                    raise ValueError(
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

                if target.is_symlink():

                    raise ValueError(
                        "Symlink targets are forbidden"
                    )

                if target.exists() and not target.is_file():

                    raise ValueError(
                        "Target is not a regular file"
                    )

                if generated_file.action == "create":

                    if target.exists():

                        raise ValueError(
                            "Create rejected: file already exists"
                        )

                elif generated_file.action == "replace":

                    if not target.exists():

                        raise ValueError(
                            "Replace rejected: file does not exist"
                        )

                else:

                    raise ValueError(
                        "Unsupported file action"
                    )

                validated_files.append(
                    (generated_file, target)
                )

            except Exception as error:

                raise ValueError(
                    f"{generated_file.path}: {error}"
                ) from error

        return validated_files

    # --------------------------------------------------
    # BACKUP
    # --------------------------------------------------

    def create_backup(self, target: Path) -> Path:

        # Revalidate before backup.

        relative_path = target.relative_to(
            self.project_root
        )

        validated_target = self.validate_path(
            relative_path.as_posix()
        )

        if validated_target.is_symlink() or not validated_target.is_file():

            raise ValueError(
                "Backup target is no longer a regular file"
            )

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S_%f")

        backup_directory = (
            self.backup_root / timestamp
        )

        backup_directory.mkdir(
            parents=True,
            exist_ok=False,
        )

        backup_file = (
            backup_directory / relative_path
        )

        backup_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(
            validated_target,
            backup_file,
        )

        return backup_file

    # --------------------------------------------------
    # BACKUP CLEANUP
    # --------------------------------------------------

    def cleanup_backups(self, backups):

        directories = {
            backup.parent
            for backup in backups.values()
            if backup is not None
        }

        for directory in directories:

            try:

                if directory.exists():

                    shutil.rmtree(directory)

            except OSError:
                # Preserve the original execution error.
                # Unused backup cleanup can be retried later.
                pass

    # --------------------------------------------------
    # FILE WRITING
    # --------------------------------------------------

    def write_file(
        self,
        target: Path,
        content: str,
        action: str,
    ):

        # Recheck path immediately before writing.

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

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Revalidate after parent directory creation.

        self.validate_path(relative_path)

        temp_file = target.with_name(
            f".{target.name}.{uuid.uuid4().hex}.tmp"
        )

        try:

            with open(
                temp_file,
                "x",
                encoding="utf-8",
            ) as file:

                file.write(content)

                file.flush()

                os.fsync(file.fileno())

            # Revalidate immediately before final operation.

            self.validate_path(relative_path)

            if action == "create":

                # Atomic exclusive creation.

                os.link(
                    temp_file,
                    target,
                )

                temp_file.unlink()

            elif action == "replace":

                if not target.is_file() or target.is_symlink():

                    raise ValueError(
                        "Replacement target is no longer a regular file"
                    )

                os.replace(
                    temp_file,
                    target,
                )

            else:

                raise ValueError(
                    "Unsupported file action"
                )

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

        for generated_file, target in reversed(
            completed_files
        ):

            try:

                # Revalidate the destination.

                relative_path = target.relative_to(
                    self.project_root
                ).as_posix()

                self.validate_path(relative_path)

                backup = backups.get(target)

                if backup is not None:

                    if not backup.is_file() or backup.is_symlink():

                        raise ValueError(
                            "Backup is missing or invalid"
                        )

                    restore_temp = target.with_name(
                        f".{target.name}.{uuid.uuid4().hex}.restore"
                    )

                    try:

                        shutil.copy2(
                            backup,
                            restore_temp,
                        )

                        os.replace(
                            restore_temp,
                            target,
                        )

                    finally:

                        if restore_temp.exists():

                            restore_temp.unlink()

                elif generated_file.action == "create":

                    if target.exists() or target.is_symlink():

                        if target.is_symlink():

                            raise ValueError(
                                "Refusing to delete symlink during rollback"
                            )

                        target.unlink()

            except Exception as error:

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

        if not self.execution_lock.acquire(
            blocking=False
        ):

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

        # STEP 1: Validate generated response.

        try:

            response = CodingAgentResponse.model_validate(
                generated_response
            )

        except ValidationError as error:

            result.status = "rejected"

            result.summary = (
                "Invalid generated response."
            )

            result.errors = [
                f"{item['loc']}: {item['msg']}"
                for item in error.errors()
            ]

            return result.model_dump()

        result.summary = response.summary

        # STEP 2: Reject empty implementation batches.

        if not response.files:

            result.status = "rejected"

            result.summary = (
                "Execution rejected. No generated files were provided."
            )

            result.errors.append(
                "Implementation batch cannot be empty."
            )

            return result.model_dump()

        # STEP 3: Verify human approval.

        try:

            approval_gate.verify_approval(
                approval_id=approval_id,
                approved_plan=approved_plan,
            )

        except ApprovalError as error:

            result.status = "rejected"

            result.summary = (
                "Human approval verification failed."
            )

            result.errors.append(str(error))

            return result.model_dump()

        # STEP 4: Validate all generated files.

        try:

            validated_files = self.validate_generated_files(
                response
            )

        except ValueError as error:

            result.status = "rejected"

            result.summary = (
                "Execution rejected. File validation failed."
            )

            result.errors.append(str(error))

            return result.model_dump()

        # STEP 5: Create backups.

        backups = {}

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

        except Exception as error:

            self.cleanup_backups(backups)

            result.status = "rejected"

            result.errors.append(
                f"Backup creation failed: {error}"
            )

            result.summary = (
                "Execution rejected because backups could not be created."
            )

            return result.model_dump()

        # STEP 6: Consume approval.
        # This approval cannot be reused.

        try:

            approval_gate.consume_approval(
                approval_id=approval_id,
                approved_plan=approved_plan,
            )

        except ApprovalError as error:

            self.cleanup_backups(backups)

            result.status = "rejected"

            result.errors.append(str(error))

            result.summary = (
                "Execution rejected. Approval was unavailable."
            )

            return result.model_dump()

        # STEP 7: Execute approved files.

        completed_files = []

        try:

            for generated_file, target in validated_files:

                # Register before writing so that a partially
                # completed operation can also be rolled back.

                completed_files.append(
                    (generated_file, target)
                )

                self.write_file(
                    target=target,
                    content=generated_file.content,
                    action=generated_file.action,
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

        except Exception as error:

            result.errors.append(
                f"Execution failed: {error}"
            )

            # STEP 8: Roll back completed operations.

            rollback_errors = self.rollback(
                completed_files,
                backups,
            )

            result.errors.extend(
                rollback_errors
            )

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