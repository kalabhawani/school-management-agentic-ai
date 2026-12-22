
import json

from pathlib import PurePosixPath
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.llm.ollama_client import ollama_client
from app.agents.approval_gate import approval_gate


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
- Only paths beginning with frontend/.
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

FILE ACTIONS:

- create: Only for new files.
- replace: Only when replacement is explicitly required
  by the approved task.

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
# GENERATED FILE VALIDATION
# --------------------------------------------------

class GeneratedFile(BaseModel):

    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=500)

    action: Literal["create", "replace"]

    description: str = Field(min_length=1, max_length=1000)

    content: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value):

        if (
            not value
            or value != value.strip()
            or "\\" in value
            or "\x00" in value
        ):
            raise ValueError("Invalid file path")

        path = PurePosixPath(value)

        # Absolute paths are forbidden.

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        # Reject path traversal.

        if ".." in value.split("/"):
            raise ValueError("Path traversal is forbidden")

        # Reject non-canonical paths.

        if path.as_posix() != value:
            raise ValueError("Non-canonical file path")

        # Only files inside frontend/ are permitted.

        if len(path.parts) < 2 or path.parts[0] != "frontend":
            raise ValueError("Frontend files only")

        # Protected directories and files.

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

        # Protected authentication files.

        protected_files = {
            "frontend/src/lib/api.ts",
            "frontend/src/services/auth.service.ts",
        }

        if path.as_posix().casefold() in protected_files:
            raise ValueError("Protected authentication file")

        return value


# --------------------------------------------------
# CODING AGENT RESPONSE VALIDATION
# --------------------------------------------------

class CodingAgentResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1, max_length=5000)

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=20,
    )

    test_plan: list[str] = Field(default_factory=list)

    assumptions: list[str] = Field(default_factory=list)


# --------------------------------------------------
# CODING AGENT
# --------------------------------------------------

class CodingAgent:

    async def process_task(
        self,
        task: str,
        product_requirements: str,
        frontend_plan: str,
        approval_id: str,
        approved_plan: str,
        backend_plan: str = "",
    ):

        # STEP 1:
        # Verify human approval.

        approval = approval_gate.verify_approval(
            approval_id=approval_id,
            approved_plan=approved_plan,
        )

        # STEP 2:
        # Prepare coding instructions.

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
11. Use create only for new files.
12. Use replace only when explicitly authorized.
13. Return valid JSON matching the required structure.
"""

        # STEP 3:
        # Generate source files.

        result = await ollama_client.generate(
            system_prompt=CODING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_format="json",
        )

        # STEP 4:
        # Parse structured output.

        try:

            parsed = json.loads(result)

        except (json.JSONDecodeError, TypeError) as error:

            raise ValueError(
                f"Coding Agent returned invalid JSON: {error}"
            ) from error

        # STEP 5:
        # Validate generated response.

        response = CodingAgentResponse.model_validate(parsed)

        # STEP 6:
        # Check duplicate paths.

        paths = [
            item.path.casefold()
            for item in response.files
        ]

        if len(paths) != len(set(paths)):

            raise ValueError(
                "Coding Agent generated duplicate file paths"
            )

        # STEP 7:
        # Return validated source files.
        #
        # CodingAgent does not write files.
        # ExecutionEngine owns file execution.

        return {
            **response.model_dump(),
            "approval_id": approval_id,
            "approval_verified": True,
        }


# --------------------------------------------------
# SINGLETON
# --------------------------------------------------

coding_agent = CodingAgent()
