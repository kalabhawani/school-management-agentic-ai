
import json

import pytest
from pydantic import ValidationError

from app.agents.coding_agent import (
    CodingAgent,
    CodingAgentResponse,
    GeneratedFile,
)


# --------------------------------------------------
# GENERATED FILE VALIDATION
# --------------------------------------------------

def test_accepts_valid_frontend_file():

    file = GeneratedFile(
        path="frontend/src/components/Header.tsx",
        action="create",
        description="Header component",
        content="export default function Header() {}",
    )

    assert file.path == "frontend/src/components/Header.tsx"


@pytest.mark.parametrize(
    "path",
    [
        "../backend/main.py",
        "backend/main.py",
        "/frontend/src/app.tsx",
        "Frontend/src/app.tsx",
        "frontend/../backend/main.py",
        "frontend//src/app.tsx",
        "frontend/.env",
        "frontend/.env.local",
        "frontend/node_modules/package/index.js",
        "frontend/.git/config",
        "frontend/src/lib/api.ts",
        "frontend/src/services/auth.service.ts",
        "frontend\\src\\app.tsx",
    ],
)
def test_rejects_invalid_paths(path):

    with pytest.raises(ValidationError):

        GeneratedFile(
            path=path,
            action="create",
            description="Invalid file",
            content="test",
        )


def test_rejects_empty_content():

    with pytest.raises(ValidationError):

        GeneratedFile(
            path="frontend/src/app.tsx",
            action="create",
            description="App",
            content="",
        )


def test_rejects_extra_generated_file_fields():

    with pytest.raises(ValidationError):

        GeneratedFile(
            path="frontend/src/app.tsx",
            action="create",
            description="App",
            content="export default function App() {}",
            unexpected="value",
        )


# --------------------------------------------------
# RESPONSE VALIDATION
# --------------------------------------------------

def test_accepts_valid_coding_agent_response():

    response = CodingAgentResponse(
        summary="Created frontend component",
        files=[
            {
                "path": "frontend/src/app/page.tsx",
                "action": "create",
                "description": "Home page",
                "content": "export default function Page() {}",
            }
        ],
    )

    assert len(response.files) == 1


def test_rejects_empty_file_list():

    with pytest.raises(ValidationError):

        CodingAgentResponse(
            summary="No files",
            files=[],
        )


def test_rejects_more_than_twenty_files():

    files = [
        {
            "path": f"frontend/src/file{i}.tsx",
            "action": "create",
            "description": "Component",
            "content": "export default function Component() {}",
        }
        for i in range(21)
    ]

    with pytest.raises(ValidationError):

        CodingAgentResponse(
            summary="Too many files",
            files=files,
        )


def test_rejects_extra_response_fields():

    with pytest.raises(ValidationError):

        CodingAgentResponse(
            summary="Test",
            files=[
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                    "description": "App",
                    "content": "test",
                }
            ],
            unexpected="value",
        )


# --------------------------------------------------
# CODING AGENT APPROVAL
# --------------------------------------------------

@pytest.mark.asyncio
async def test_process_task_verifies_approval(monkeypatch):

    agent = CodingAgent()

    def reject_approval(**kwargs):

        raise ValueError("Approval rejected")

    monkeypatch.setattr(
        "app.agents.coding_agent.approval_gate.verify_approval",
        reject_approval,
    )

    with pytest.raises(ValueError, match="Approval rejected"):

        await agent.process_task(
            task="Create login page",
            product_requirements="Login page",
            frontend_plan="Create React page",
            approval_id="invalid",
            approved_plan="Invalid plan",
            approved_files=[
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                }
            ],
        )




@pytest.mark.asyncio
async def test_process_task_rejects_invalid_json(monkeypatch):

    agent = CodingAgent()

    monkeypatch.setattr(
        "app.agents.coding_agent.approval_gate.verify_approval",
        lambda **kwargs: {
            "approval_id": "test-id",
            "status": "approved",
        },
    )

    async def mock_generate(**kwargs):
        return "invalid json"

    monkeypatch.setattr(
        "app.agents.coding_agent.ollama_client.generate",
        mock_generate,
    )

    with pytest.raises(ValueError, match="invalid JSON"):

        await agent.process_task(
            task="Create login page",
            product_requirements="Login page",
            frontend_plan="Create React page",
            approval_id="test-id",
            approved_plan="Approved plan",
            approved_files=[
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                }
            ],
        )


@pytest.mark.asyncio
async def test_process_task_rejects_duplicate_paths(monkeypatch):

    agent = CodingAgent()

    monkeypatch.setattr(
        "app.agents.coding_agent.approval_gate.verify_approval",
        lambda **kwargs: {
            "approval_id": "test-id",
            "status": "approved",
        },
    )

    async def mock_generate(**kwargs):

        return json.dumps({
            "summary": "Duplicate files",
            "files": [
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                    "description": "First",
                    "content": "first",
                },
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                    "description": "Second",
                    "content": "second",
                },
            ],
        })

    monkeypatch.setattr(
        "app.agents.coding_agent.ollama_client.generate",
        mock_generate,
    )

    with pytest.raises(ValueError, match="duplicate file paths"):

        await agent.process_task(
            task="Create page",
            product_requirements="Page",
            frontend_plan="Create page",
            approval_id="test-id",
            approved_plan="Approved plan",
            approved_files=[
                {
                    "path": "frontend/src/app.tsx",
                    "action": "create",
                }
            ],
        )
