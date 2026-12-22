
import json

from pathlib import PurePosixPath
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.llm.ollama_client import ollama_client
from app.agents.approval_gate import approval_gate


MAX_FILES = 20
MAX_FILE_SIZE = 100_000
MAX_TOTAL_SIZE = 1_000_000

MAX_TEST_PLAN_ITEMS = 20
MAX_ASSUMPTIONS = 20

AUTHORIZATION_VERSION = 1


CODING_SYSTEM_PROMPT = """
You are an autonomous Senior Software Engineer Coding Agent.

Your job is to convert human-approved technical plans
into actual, complete frontend source files.

PROJECT TECHNOLOGY:

- Next.js 16
- React 19
- TypeScript
- Existing project architecture

STRICT SCOPE:

- Frontend files only.
- Only paths explicitly listed in the approved file manifest.
- Do not generate backend files.
- Do not generate database migrations.
- Do not generate deployment configuration.

RULES:

1. Generate actual source code, not instructions.
2. Return complete file contents.
3. Preserve existing project architecture.
4. Do not invent existing dependencies.
5. Do not introduce Redis.
6. Do not introduce paid APIs.
7. Do not use mock authentication.
8. Do not hardcode credentials.
9. Do not store authentication tokens in localStorage
   or sessionStorage.
10. Do not modify authentication or security files.
11. Do not delete files.
12. Do not generate shell commands.
13. Do not claim files have been written.
14. Do not claim tests have been executed.
15. Do not include Markdown code fences.
16. Do not include explanations outside JSON.
17. Do not introduce unapproved functionality.
18. Do not modify files outside the approved task.
19. Do not invent additional file paths.
20. Do not change the approved file actions.

FILE ACTIONS:

- create: Only for paths approved with action "create".
- replace: Only for paths approved with action "replace".
- Never change a create action into replace.
- Never change a replace action into create.
- Do not omit approved files.
- Return exactly the files listed in the approved manifest.

OUTPUT:

Return valid JSON only.

{
  "summary": "Implementation summary",
  "files": [
    {
      "path": "frontend/relative/path",
      "action": "create",
      "description": "Purpose",
      "content": "Complete source code"
    }
  ],
  "test_plan": [],
  "assumptions": []
}
"""


# --------------------------------------------------
# PATH VALIDATION
# --------------------------------------------------

FORBIDDEN_PATH_PARTS = {
    ".env",
    ".git",
    ".next",
    "node_modules",
    ".venv",
    "__pycache__",
}

PROTECTED_FILES = {
    "frontend/src/lib/api.ts",
    "frontend/src/services/auth.service.ts",
    "frontend/middleware.ts",
    "frontend/proxy.ts",
    "frontend/src/middleware.ts",
    "frontend/src/proxy.ts",
}


def validate_frontend_path(value: str) -> str:

    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "\\" in value
        or "\x00" in value
    ):
        raise ValueError("Invalid file path")

    path = PurePosixPath(value)

    if path.is_absolute():
        raise ValueError("Absolute paths are forbidden")

    if ".." in value.split("/"):
        raise ValueError("Path traversal is forbidden")

    if path.as_posix() != value:
        raise ValueError("Non-canonical file path")

    if len(path.parts) < 2 or path.parts[0] != "frontend":
        raise ValueError("Frontend files only")

    if any(
        part.casefold() in FORBIDDEN_PATH_PARTS
        or part.casefold().startswith(".env.")
        for part in path.parts
    ):
        raise ValueError("Protected path")

    if value.casefold() in PROTECTED_FILES:
        raise ValueError("Protected authentication or security file")

    return value


# --------------------------------------------------
# APPROVED FILE MANIFEST
# --------------------------------------------------

class ApprovedFile(BaseModel):

    model_config = ConfigDict(extra="forbid")

    path: str = Field(
        min_length=1,
        max_length=500,
    )

    action: Literal["create", "replace"]

    @field_validator("path")
    @classmethod
    def validate_path(cls, value):

        return validate_frontend_path(value)


class ApprovedFileManifest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    files: list[ApprovedFile] = Field(
        min_length=1,
        max_length=MAX_FILES,
    )

    @model_validator(mode="after")
    def validate_unique_paths(self):

        paths = [
            item.path.casefold()
            for item in self.files
        ]

        if len(paths) != len(set(paths)):
            raise ValueError(
                "Approved manifest contains duplicate paths."
            )

        return self


# --------------------------------------------------
# GENERATED FILE VALIDATION
# --------------------------------------------------

class GeneratedFile(BaseModel):

    model_config = ConfigDict(extra="forbid")

    path: str = Field(
        min_length=1,
        max_length=500,
    )

    action: Literal["create", "replace"]

    description: str = Field(
        min_length=1,
        max_length=1000,
    )

    content: str = Field(
        min_length=1,
        max_length=MAX_FILE_SIZE,
    )

    @field_validator("path")
    @classmethod
    def validate_path(cls, value):

        return validate_frontend_path(value)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):

        if not value.strip():
            raise ValueError("Generated file content cannot be empty.")

        if len(value.encode("utf-8")) > MAX_FILE_SIZE:
            raise ValueError(
                f"Generated file exceeds {MAX_FILE_SIZE} bytes."
            )

        return value


# --------------------------------------------------
# CODING AGENT RESPONSE VALIDATION
# --------------------------------------------------

class CodingAgentResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(
        min_length=1,
        max_length=5000,
    )

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=MAX_FILES,
    )

    test_plan: list[str] = Field(
        default_factory=list,
        max_length=MAX_TEST_PLAN_ITEMS,
    )

    assumptions: list[str] = Field(
        default_factory=list,
        max_length=MAX_ASSUMPTIONS,
    )

    @field_validator("test_plan", "assumptions")
    @classmethod
    def validate_text_lists(cls, values):

        for value in values:

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "Test plan and assumptions must contain non-empty strings."
                )

            if len(value) > 2000:
                raise ValueError(
                    "Test plan and assumption entries cannot exceed 2000 characters."
                )

        return values

    @model_validator(mode="after")
    def validate_total_content_size(self):

        total_size = sum(
            len(item.content.encode("utf-8"))
            for item in self.files
        )

        if total_size > MAX_TOTAL_SIZE:
            raise ValueError(
                f"Generated files exceed the {MAX_TOTAL_SIZE}-byte batch limit."
            )

        paths = [
            item.path.casefold()
            for item in self.files
        ]

        if len(paths) != len(set(paths)):
            raise ValueError(
                "Coding Agent generated duplicate file paths."
            )

        return self


# --------------------------------------------------
# CODING AGENT
# --------------------------------------------------

class CodingAgent:

    @staticmethod
    def _validate_task_inputs(
        task,
        product_requirements,
        frontend_plan,
        backend_plan,
        approved_plan,
    ):

        values = {
            "task": task,
            "product_requirements": product_requirements,
            "frontend_plan": frontend_plan,
            "backend_plan": backend_plan,
            "approved_plan": approved_plan,
        }

        limits = {
            "task": 20000,
            "product_requirements": 20000,
            "frontend_plan": 20000,
            "backend_plan": 20000,
            "approved_plan": 30000,
        }

        for name, value in values.items():

            if not isinstance(value, str):
                raise ValueError(
                    f"{name} must be a string."
                )

            if name != "backend_plan" and not value.strip():
                raise ValueError(
                    f"{name} cannot be empty."
                )

            if len(value) > limits[name]:
                raise ValueError(
                    f"{name} exceeds its maximum allowed length."
                )

    @staticmethod
    def _build_implementation_payload(
        task,
        product_requirements,
        frontend_plan,
        backend_plan,
        approved_files,
    ):
        """
        This structure must be identical when approval is created,
        verified, and consumed.
        """

        return {
            "authorization_version": AUTHORIZATION_VERSION,
            "task": task,
            "product_requirements": product_requirements,
            "frontend_plan": frontend_plan,
            "backend_plan": backend_plan,
            "approved_files": [
                item.model_dump()
                for item in approved_files.files
            ],
        }

    @staticmethod
    def _validate_against_manifest(
        generated_files,
        approved_manifest,
    ):

        approved = {
            item.path.casefold(): item
            for item in approved_manifest.files
        }

        generated = {
            item.path.casefold(): item
            for item in generated_files
        }

        # Every generated file must be authorized.

        for path, generated_file in generated.items():

            approved_file = approved.get(path)

            if approved_file is None:
                raise ValueError(
                    f"Generated file is not approved: {generated_file.path}"
                )

            if generated_file.action != approved_file.action:
                raise ValueError(
                    f"Generated action is not approved for: {generated_file.path}"
                )

        # Every approved file must be generated.
        # This prevents silent omission of approved work.

        missing = set(approved.keys()) - set(generated.keys())

        if missing:

            missing_paths = [
                approved[path].path
                for path in sorted(missing)
            ]

            raise ValueError(
                "Coding Agent omitted approved files: "
                + ", ".join(missing_paths)
            )

    async def process_task(
        self,
        task: str,
        product_requirements: str,
        frontend_plan: str,
        approval_id: str,
        approved_plan: str,
        approved_files: list[dict],
        backend_plan: str = "",
    ):

        # STEP 1:
        # Validate input data.

        self._validate_task_inputs(
            task=task,
            product_requirements=product_requirements,
            frontend_plan=frontend_plan,
            backend_plan=backend_plan,
            approved_plan=approved_plan,
        )

        # STEP 2:
        # Validate the human-approved file manifest.

        manifest = ApprovedFileManifest(
            files=approved_files,
        )

        # STEP 3:
        # Construct the complete implementation payload.

        implementation_payload = self._build_implementation_payload(
            task=task,
            product_requirements=product_requirements,
            frontend_plan=frontend_plan,
            backend_plan=backend_plan,
            approved_files=manifest,
        )

        # STEP 4:
        # Verify human approval against the complete payload.

        approval = approval_gate.verify_approval(
            approval_id=approval_id,
            approved_plan=approved_plan,
            implementation_payload=implementation_payload,
        )

        # STEP 5:
        # Prepare coding instructions.

        manifest_json = json.dumps(
            implementation_payload["approved_files"],
            indent=2,
            ensure_ascii=False,
        )

        user_prompt = f"""
HUMAN APPROVAL:

Approval ID: {approval["approval_id"]}

Approval status: {approval["status"]}

APPROVED IMPLEMENTATION PLAN:

{approved_plan}

APPROVED DEVELOPMENT TASK:

{task}

PRODUCT REQUIREMENTS:

{product_requirements}

FRONTEND TECHNICAL PLAN:

{frontend_plan}

BACKEND TECHNICAL PLAN:

{backend_plan or "No backend implementation is authorized."}

EXACT APPROVED FILE MANIFEST:

{manifest_json}

IMPLEMENTATION INSTRUCTIONS:

1. Implement frontend files only.
2. Follow the approved plan.
3. Do not change product requirements.
4. Do not introduce unapproved features.
5. Do not generate backend files.
6. Generate complete source files.
7. Use only existing dependencies unless the approved plan
   explicitly authorizes a dependency change.
8. Do not modify protected authentication files.
9. Do not write files or execute commands.
10. Do not delete existing files.
11. Use exactly the paths and actions in the approved manifest.
12. Do not add files.
13. Do not omit files.
14. Do not change create into replace or replace into create.
15. Return valid JSON matching the required structure.
"""

        # STEP 6:
        # Generate source files.

        result = await ollama_client.generate(
            system_prompt=CODING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_format="json",
        )

        # STEP 7:
        # Parse structured output.

        try:

            parsed = json.loads(result)

        except (json.JSONDecodeError, TypeError) as error:

            raise ValueError(
                f"Coding Agent returned invalid JSON: {error}"
            ) from error

        # STEP 8:
        # Validate generated response.

        response = CodingAgentResponse.model_validate(parsed)

        # STEP 9:
        # Independently enforce approved file manifest.

        self._validate_against_manifest(
            generated_files=response.files,
            approved_manifest=manifest,
        )

        # STEP 10:
        # Return validated source files.
        #
        # CodingAgent does not write files.
        # ExecutionEngine must independently verify approval
        # and the manifest before performing any filesystem operation.

        return {
            **response.model_dump(),
            "approval_id": approval_id,
            "approval_verified": True,
            "implementation_payload": implementation_payload,
            "authorization_version": AUTHORIZATION_VERSION,
        }


# --------------------------------------------------
# SINGLETON
# --------------------------------------------------

coding_agent = CodingAgent()
