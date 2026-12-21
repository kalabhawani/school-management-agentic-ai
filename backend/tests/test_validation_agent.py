
import json

import pytest

from unittest.mock import AsyncMock, patch

from app.agents.validation_agent import (
    ValidationAgent,
    ValidationAgentError,
)

from app.schemas.validation import ValidationResult


def valid_response(**overrides):

    result = {
        "verdict": "PASSED",

        "confirmed_decisions_checked": [
            "SUPER_ADMIN only",
            "Redis deferred",
            "Next.js frontend",
            "FastAPI backend",
            "PostgreSQL database",
            "Planning-only workflow",
            "Human approval required",
        ],

        "deterministic_findings_checked": [],

        "scope_violations": [],

        "critical_issues": [],

        "warnings": [],

        "open_questions": [],

        "missing_requirements": [],

        "unsupported_claims": [],

        "readiness_recommendation": (
            "Plans satisfy the current requirements."
        ),
    }

    result.update(overrides)

    # Supply a valid technical issue for NEEDS_REVISION.

    if result["verdict"] == "NEEDS_REVISION":

        result["critical_issues"] = [
            {
                "issue": (
                    "Frontend and backend plans contain "
                    "unresolved technical inconsistencies."
                ),
                "responsible_agent": "Frontend",
                "required_change": (
                    "Correct the API contract mismatch and "
                    "review authorization requirements."
                ),
                "priority": "HIGH",
            }
        ]

        result["readiness_recommendation"] = (
            "Technical revisions are required."
        )

    # Supply a human decision for PASS_WITH_OPEN_QUESTIONS.

    elif result["verdict"] == "PASS_WITH_OPEN_QUESTIONS":

        result["open_questions"] = [
            "A human decision is required."
        ]

    # Supply a human-owned critical issue for BLOCKED.

    elif result["verdict"] == "BLOCKED":

        result["critical_issues"] = [
            {
                "issue": (
                    "A confirmed decision conflict requires "
                    "human intervention."
                ),
                "responsible_agent": "Human",
                "required_change": (
                    "Resolve the decision before proceeding."
                ),
                "priority": "HIGH",
            }
        ]

    return json.dumps(result)


@pytest.fixture
def agent():

    return ValidationAgent()


@pytest.fixture
def task_data():

    return {
        "task": "Create school management login planning.",

        "product_requirements": "SUPER_ADMIN login only.",

        "frontend_plan": "Next.js login page.",

        "backend_plan": "FastAPI authentication API.",

        "deterministic_findings": [],

        "revision_round": 0,
    }


@pytest.mark.asyncio
async def test_valid_response_returns_validation_result(
    agent,
    task_data,
):

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(),
    ):

        result = await agent.process_task(**task_data)

    assert isinstance(result, ValidationResult)

    assert result.verdict == "PASSED"


@pytest.mark.asyncio
async def test_invalid_json_raises_agent_error(
    agent,
    task_data,
):

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value="invalid json",
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_invalid_schema_raises_agent_error(
    agent,
    task_data,
):

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=json.dumps({
            "verdict": "INVALID",
            "readiness_recommendation": "Invalid",
        }),
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_missing_deterministic_finding_raises_error(
    agent,
    task_data,
):

    task_data["deterministic_findings"] = [
        "Frontend API path mismatch."
    ]

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(),
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_all_deterministic_findings_acknowledged(
    agent,
    task_data,
):

    findings = [
        "Frontend API path mismatch.",
        "Missing authorization check.",
    ]

    task_data["deterministic_findings"] = findings

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(
            verdict="NEEDS_REVISION",
            deterministic_findings_checked=findings,
        ),
    ):

        result = await agent.process_task(**task_data)

    assert result.verdict == "NEEDS_REVISION"

    assert result.deterministic_findings_checked == findings


@pytest.mark.asyncio
async def test_empty_deterministic_findings(
    agent,
    task_data,
):

    task_data["deterministic_findings"] = []

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(),
    ):

        result = await agent.process_task(**task_data)

    assert isinstance(result, ValidationResult)


@pytest.mark.asyncio
async def test_non_string_response_raises_agent_error(
    agent,
    task_data,
):

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value={"unexpected": "response"},
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_extra_deterministic_finding_raises_error(
    agent,
    task_data,
):

    task_data["deterministic_findings"] = [
        "Frontend API path mismatch."
    ]

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(
            deterministic_findings_checked=[
                "Frontend API path mismatch.",
                "Invented finding.",
            ],
        ),
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_duplicate_deterministic_finding_raises_error(
    agent,
    task_data,
):

    task_data["deterministic_findings"] = [
        "Frontend API path mismatch."
    ]

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        return_value=valid_response(
            deterministic_findings_checked=[
                "Frontend API path mismatch.",
                "Frontend API path mismatch.",
            ],
        ),
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)


@pytest.mark.asyncio
async def test_llm_exception_raises_agent_error(
    agent,
    task_data,
):

    with patch(
        "app.agents.validation_agent.ollama_client.generate",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Ollama unavailable"),
    ):

        with pytest.raises(ValidationAgentError):

            await agent.process_task(**task_data)
