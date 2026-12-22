import hashlib
import json
import uuid

from pathlib import PurePosixPath
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


MAX_IMPLEMENTATION_FILES = 20
MAX_FILE_CONTENT_BYTES = 1_000_000


class ImplementationFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    action: Literal["create", "replace"]
    description: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        if (
            not value
            or value != value.strip()
            or "\\" in value
            or "\x00" in value
        ):
            raise ValueError("Invalid file path")

        path = PurePosixPath(value)

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        if ".." in path.parts:
            raise ValueError("Path traversal is forbidden")

        # PurePosixPath normalizes repeated separators and "." segments.
        # Require the submitted value to already be canonical.
        if path.as_posix() != value:
            raise ValueError("Non-canonical file paths are forbidden")

        if (
            not path.parts
            or path.parts[0].casefold() != "frontend"
            or len(path.parts) < 2
        ):
            raise ValueError("Frontend files only")

        forbidden = {
            ".env",
            ".git",
            ".next",
            "node_modules",
            ".venv",
            "__pycache__",
        }

        if any(
            part.casefold() in forbidden
            or part.casefold().startswith(".env.")
            for part in path.parts
        ):
            raise ValueError("Protected path")

        protected_files = {
            "frontend/src/lib/api.ts",
            "frontend/src/services/auth.service.ts",
        }

        if path.as_posix().casefold() in protected_files:
            raise ValueError("Protected authentication file")

        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Description cannot be blank.")
        return value

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Content cannot be blank.")

        if len(value.encode("utf-8")) > MAX_FILE_CONTENT_BYTES:
            raise ValueError(
                f"File content exceeds the {MAX_FILE_CONTENT_BYTES}-byte limit."
            )

        return value

    @property
    def content_sha256(self) -> str:
        return hashlib.sha256(
            self.content.encode("utf-8")
        ).hexdigest()


class ImplementationProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        min_length=1,
    )

    plan_approval_id: str = Field(min_length=1)

    summary: str = Field(min_length=1, max_length=2000)

    files: list[ImplementationFile] = Field(
        min_length=1,
        max_length=MAX_IMPLEMENTATION_FILES,
    )

    @field_validator("proposal_id", "plan_approval_id", "summary")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field cannot contain only whitespace.")
        return value

    @model_validator(mode="after")
    def validate_unique_paths(self):
        paths = [
            item.path.casefold()
            for item in self.files
        ]

        if len(paths) != len(set(paths)):
            raise ValueError(
                "Implementation proposal contains duplicate paths"
            )

        return self

    def canonical_payload(self) -> dict:
        return {
            "plan_approval_id": self.plan_approval_id,
            "summary": self.summary,
            "files": [
                {
                    "path": item.path,
                    "action": item.action,
                    "description": item.description,
                    "content_sha256": item.content_sha256,
                }
                for item in sorted(
                    self.files,
                    key=lambda file: file.path.casefold(),
                )
            ],
        }

    @property
    def proposal_sha256(self) -> str:
        canonical_json = json.dumps(
            self.canonical_payload(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        return hashlib.sha256(
            canonical_json.encode("utf-8")
        ).hexdigest()
