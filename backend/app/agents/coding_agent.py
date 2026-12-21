
import json
from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.llm.ollama_client import ollama_client


CODING_SYSTEM_PROMPT = """
You are an autonomous Senior Software Engineer Coding Agent.

Your job is to convert approved technical plans into actual,
complete, working source files.

PROJECT TECHNOLOGY:
- Frontend: Next.js 16
- React 19
- TypeScript
- Backend: FastAPI
- Database: PostgreSQL
- AI: Ollama with Qwen3:4B

RULES:

1. Generate actual source code, not implementation instructions.
2. Return complete file contents, never partial snippets.
3. Do not invent existing files or dependencies.
4. Preserve the existing project architecture.
5. Do not modify authentication or security configuration
   unless explicitly required by the approved task.
6. Do not introduce Redis.
7. Do not introduce paid APIs.
8. Do not use mock authentication or hardcoded credentials.
9. Do not store authentication tokens in localStorage
   or sessionStorage.
10. Use the existing FastAPI authentication API.
11. Do not claim that files have been written.
12. Do not claim that tests have been executed.
13. Do not include Markdown code fences.
14. Do not generate shell commands.
15. Do not delete files.

OUTPUT REQUIREMENT:

Return valid JSON only.

Required structure:

{
  "summary": "Implementation summary",
  "files": [
    {
      "path": "frontend/relative/path",
      "action": "create",
      "description": "Purpose of the file",
      "content": "Complete source code"
    }
  ],
  "test_plan": [
    "Test description"
  ],
  "assumptions": [
    "Any assumptions"
  ]
}

The files array must contain complete source files.

Never include explanations outside the JSON object.
"""


class GeneratedFile(BaseModel):

    path: str

    action: Literal["create", "replace"]

    description: str

    content: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def validate_path(cls, value):

        path = PurePosixPath(value)

        if path.is_absolute():
            raise ValueError("Absolute paths are forbidden")

        if ".." in path.parts:
            raise ValueError("Path traversal is forbidden")

        if not value.startswith("frontend/"):
            raise ValueError(
                "Coding Agent v1 only supports frontend files"
            )

        forbidden = {
            ".env",
            ".env.local",
            ".git",
            ".next",
            "node_modules",
            ".venv",
        }

        if any(part in forbidden for part in path.parts):
            raise ValueError("Protected path")

        return value


class CodingAgentResponse(BaseModel):

    summary: str

    files: list[GeneratedFile] = Field(
        min_length=1,
        max_length=20,
    )

    test_plan: list[str]

    assumptions: list[str]


class CodingAgent:

    async def process_task(
        self,
        task: str,
        product_requirements: str,
        frontend_plan: str,
        backend_plan: str = "",
    ):

        user_prompt = f"""
APPROVED DEVELOPMENT TASK:

{task}

PRODUCT REQUIREMENTS:

{product_requirements}

FRONTEND TECHNICAL PLAN:

{frontend_plan}

BACKEND TECHNICAL PLAN:

{backend_plan or "Frontend-only task. No backend changes requested."}

Generate the actual implementation.

IMPORTANT:

- Generate complete files.
- Use the existing Next.js project.
- Do not invent existing dependencies.
- Use the existing backend authentication contract.
- Only generate frontend/ files.
- Return valid JSON matching the required structure.
- Do not write files or execute commands.
"""

        result = await ollama_client.generate(
            system_prompt=CODING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_format="json",
        )

        try:
            parsed = json.loads(result)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Coding Agent returned invalid JSON: {error}"
            ) from error

        response = CodingAgentResponse.model_validate(parsed)

        paths = [item.path for item in response.files]

        if len(paths) != len(set(paths)):
            raise ValueError(
                "Coding Agent generated duplicate file paths"
            )

        return response.model_dump()


coding_agent = CodingAgent()
