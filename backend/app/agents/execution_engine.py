
import os
import uuid
import shutil

from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, Field, ValidationError

from app.agents.coding_agent import CodingAgentResponse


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

    def validate_path(self, relative_path: str) -> Path:

        if not relative_path:
            raise ValueError("Empty file path is forbidden")

        if "\\" in relative_path or "\x00" in relative_path:
            raise ValueError("Invalid path characters")

        path = PurePosixPath(relative_path)

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        if ".." in path.parts:
            raise ValueError("Path traversal is forbidden")

        if not path.parts or path.parts[0].casefold() != "frontend":
            raise ValueError(
                "Execution Engine v1 supports frontend files only"
            )

        if any(
            part.casefold() in self.protected_directories
            for part in path.parts
        ):
            raise ValueError("Protected directory")

        for part in path.parts:
            name = part.casefold()

            if name == ".env" or name.startswith(".env."):
                raise ValueError("Sensitive environment file forbidden")

            if name.endswith((".pem", ".key", ".p12")):
                raise ValueError("Sensitive file type is forbidden")

        normalized = path.as_posix().casefold()

        if normalized in {
            item.casefold() for item in self.protected_files
        }:
            raise ValueError("Protected authentication file")

        root = self.project_root.resolve()
        target = root.joinpath(*path.parts)

        resolved = target.resolve(strict=False)

        try:
            resolved.relative_to(root)
        except ValueError:
            raise ValueError("File path escapes project root")

        current = root

        for part in path.parts:
            current = current / part

            if current.is_symlink():
                raise ValueError("Symlinks are forbidden")

        return target

    def create_backup(self, target: Path) -> Path:

        relative_path = target.relative_to(self.project_root)

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S_%f")

        backup_file = (
            self.backup_root / timestamp / relative_path
        )

        backup_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copy2(target, backup_file)

        return backup_file

    def write_file(
        self,
        target: Path,
        content: str,
        action: str
    ):

        target.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_file = target.with_name(
            f".{target.name}.{uuid.uuid4().hex}.tmp"
        )

        try:
            with open(
                temp_file,
                "x",
                encoding="utf-8"
            ) as file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())

            if action == "create":
                # Hard-link creation is exclusive:
                # it fails if the destination already exists.
                os.link(temp_file, target)
                temp_file.unlink()

            else:
                os.replace(temp_file, target)

        finally:
            if temp_file.exists():
                temp_file.unlink()

    def rollback(
        self,
        validated_files,
        backups
    ):

        rollback_errors = []

        for generated_file, target in reversed(validated_files):

            try:
                backup = backups.get(target)

                if backup is not None:
                    restore_temp = target.with_name(
                        f".{target.name}.{uuid.uuid4().hex}.restore"
                    )

                    try:
                        shutil.copy2(backup, restore_temp)
                        os.replace(restore_temp, target)
                    finally:
                        if restore_temp.exists():
                            restore_temp.unlink()

                elif generated_file.action == "create":
                    if target.exists() or target.is_symlink():
                        target.unlink()

            except Exception as error:
                rollback_errors.append(
                    f"{target}: rollback failed: {error}"
                )

        return rollback_errors

    def execute(self, generated_response: dict) -> dict:

        result = ExecutionResult(
            status="pending",
            summary="Validating generated files."
        )

        # STEP 1: Validate response.

        try:
            response = CodingAgentResponse.model_validate(
                generated_response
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

        # STEP 2: Validate all files before writing.

        validated_files = []
        seen_paths = set()

        for generated_file in response.files:

            try:
                normalized = (
                    PurePosixPath(
                        generated_file.path
                    ).as_posix().casefold()
                )

                if normalized in seen_paths:
                    raise ValueError("Duplicate file path")

                seen_paths.add(normalized)

                target = self.validate_path(
                    generated_file.path
                )

                if len(
                    generated_file.content.encode("utf-8")
                ) > self.max_file_size:
                    raise ValueError("File exceeds 1 MB limit")

                if target.exists() and not target.is_file():
                    raise ValueError("Target is not a regular file")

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

                validated_files.append(
                    (generated_file, target)
                )

            except Exception as error:
                result.errors.append(
                    f"{generated_file.path}: {error}"
                )

        # STEP 3: Reject entire batch if invalid.

        if result.errors:
            result.status = "rejected"
            result.summary = (
                "Execution rejected. No files were written."
            )

            return result.model_dump()

        # STEP 4: Create backups before execution.

        backups = {}

        try:
            for generated_file, target in validated_files:

                if generated_file.action == "replace":

                    backup = self.create_backup(target)
                    backups[target] = backup

                    result.backups_created.append(
                        str(
                            backup.relative_to(self.project_root)
                        )
                    )

                else:
                    backups[target] = None

        except Exception as error:
            result.status = "rejected"
            result.errors.append(
                f"Backup creation failed: {error}"
            )
            result.summary = (
                "Execution rejected because backups could not "
                "be created."
            )

            return result.model_dump()

        # STEP 5: Execute files.

        try:
            for generated_file, target in validated_files:

                self.write_file(
                    target,
                    generated_file.content,
                    generated_file.action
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
                "All generated files were written successfully."
            )

        except Exception as error:

            result.errors.append(
                f"Execution failed: {error}"
            )

            # STEP 6: Roll back the complete batch.

            rollback_errors = self.rollback(
                validated_files,
                backups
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
                    "Execution failed. All file changes were rolled back."
                )

        return result.model_dump()


execution_engine = ExecutionEngine()
