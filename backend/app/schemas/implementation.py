
import hashlib
import json
import uuid

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class ImplementationFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    action: Literal["create", "replace"]
    description: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        from pathlib import PurePosixPath

        path = PurePosixPath(value)

        if (
            not value
            or "\\" in value
            or "\x00" in value
        ):
            raise ValueError("Invalid file path")

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        if ".." in path.parts:
            raise ValueError("Path traversal is forbidden")

        if (
            not path.parts
            or path.parts[0].casefold() != "frontend"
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

    @property
    def content_sha256(self) -> str:
        return hashlib.sha256(
            self.content.encode("utf-8")
        ).hexdigest()


class ImplementationProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proposal_id: str = Field(
        default_factory=lambda: str(uuid.uuid4())
    )

    plan_approval_id: str = Field(min_length=1)

    summary: str = Field(min_length=1, max_length=2000)

    files: list[ImplementationFile] = Field(
        min_length=1,
        max_length=20,
    )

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
