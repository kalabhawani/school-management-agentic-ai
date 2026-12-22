
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import app.agents.orchestrator as orchestrator_module

from app.agents.orchestrator import OrchestratorAgent
from app.schemas.validation import ValidationResult, ValidationIssue


def make_validation_result(verdict):

    data = {
        "verdict": verdict,
        "readiness_recommendation": "Validation completed.",
    }

    if verdict == "BLOCKED":
        data["critical_issues"] = [
            ValidationIssue(
                issue="Confirmed decision conflict.",
                responsible_agent="Human",
                required_change="Human intervention required.",
                priority="HIGH",
            )
        ]

    elif verdict == "NEEDS_REVISION":
        data["critical_issues"] = [
            ValidationIssue(
                issue="Missing API authorization.",
                responsible_agent="Backend",
                required_change="Add authorization checks.",
                priority="HIGH",
            )
        ]

    elif verdict == "PASS_WITH_OPEN_QUESTIONS":
        data["open_questions"] = [
            "Confirm the reporting requirements."
        ]

    return ValidationResult(**data)


@pytest.fixture
def setup_orchestrator(monkeypatch):

    product = SimpleNamespace(
        process_task=AsyncMock(
            return_value="Product requirements"
        )
    )

    frontend = SimpleNamespace(
        process_task=AsyncMock(
            return_value="Frontend plan"
        )
    )

    backend = SimpleNamespace(
        process_task=AsyncMock(
            return_value="Backend plan"
        )
    )

    validation = SimpleNamespace(
        process_task=AsyncMock(
            return_value=make_validation_result("PASSED")
        )
    )

    monkeypatch.setattr(
        orchestrator_module,
        "product_agent",
        product,
    )

    monkeypatch.setattr(
        orchestrator_module,
        "frontend_agent",
        frontend,
    )

    monkeypatch.setattr(
        orchestrator_module,
        "backend_agent",
        backend,
    )

    monkeypatch.setattr(
        orchestrator_module,
        "validation_agent",
        validation,
    )

    monkeypatch.setattr(
        orchestrator_module,
        "validate_plans",
        lambda **kwargs: [],
    )

    agent = OrchestratorAgent()

    return agent, product, frontend, backend, validation


@pytest.mark.asyncio
async def test_successful_planning_workflow(setup_orchestrator):

    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    result = await agent.process_task(
        "Create school management login."
    )

    assert result["validation_status"] == "PASSED"
    assert result["approval_required"] is True
    assert result["coding_agent_enabled"] is False

    product.process_task.assert_awaited_once()
    frontend.process_task.assert_awaited_once()
    backend.process_task.assert_awaited_once()
    validation.process_task.assert_awaited_once()


@pytest.mark.asyncio
async def test_blocked_workflow_stops_revision(setup_orchestrator):

    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.return_value = (
        make_validation_result("BLOCKED")
    )

    result = await agent.process_task(
        "Create school management login."
    )

    assert result["validation_status"] == "BLOCKED"
    assert result["revision_rounds"] == 0

    frontend.process_task.assert_awaited_once()
    backend.process_task.assert_awaited_once()


@pytest.mark.asyncio
async def test_successful_revision_cycle(setup_orchestrator):

    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.side_effect = [
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("PASSED"),
    ]

    result = await agent.process_task(
        "Create school management login."
    )

    assert result["validation_status"] == "PASSED"
    assert result["revision_rounds"] == 1

    assert validation.process_task.await_count == 2

    assert frontend.process_task.await_count == 2
    assert backend.process_task.await_count == 2


@pytest.mark.asyncio
async def test_revision_limit_requires_human_review(
    setup_orchestrator,
):

    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.side_effect = [
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("NEEDS_REVISION"),
    ]

    result = await agent.process_task(
        "Create school management login."
    )

    assert result["validation_status"] == "NEEDS_HUMAN_REVIEW"
    assert result["revision_rounds"] == 2

    assert validation.process_task.await_count == 3

    assert frontend.process_task.await_count == 3
    assert backend.process_task.await_count == 3

    assert result["coding_agent_enabled"] is False


@pytest.mark.asyncio
async def test_open_questions_require_human_review(
    setup_orchestrator,
):

    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.return_value = (
        make_validation_result("PASS_WITH_OPEN_QUESTIONS")
    )

    result = await agent.process_task(
        "Create school management login."
    )

    assert (
        result["validation_status"]
        == "PASS_WITH_OPEN_QUESTIONS"
    )

    assert result["approval_required"] is True
    assert result["coding_agent_enabled"] is False


def test_blocked_verdict_routes_to_combine(setup_orchestrator):

    agent, *_ = setup_orchestrator

    state = {
        "validation_result": make_validation_result("BLOCKED"),
        "revision_count": 0,
        "revision_required": False,
    }

    assert (
        agent.route_after_validation(state)
        == "combine_results"
    )


def test_revision_limit_routes_to_combine(setup_orchestrator):

    agent, *_ = setup_orchestrator

    state = {
        "validation_result": make_validation_result(
            "NEEDS_REVISION"
        ),
        "revision_count": 2,
        "revision_required": True,
    }

    assert (
        agent.route_after_validation(state)
        == "combine_results"
    )

@pytest.mark.asyncio
async def test_revision_method_enforces_maximum_limit(
    setup_orchestrator,
):
    agent, *_ = setup_orchestrator

    state = {
        "revision_count": 2,
    }

    with pytest.raises(
        RuntimeError,
        match="Maximum plan revision rounds exceeded",
    ):
        await agent.revise_plans(state)

@pytest.mark.asyncio
async def test_backend_receives_revised_frontend_plan(
    setup_orchestrator,
):
    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    frontend.process_task.side_effect = [
        "Original frontend plan",
        "Revised frontend plan",
    ]

    validation.process_task.side_effect = [
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("PASSED"),
    ]

    await agent.process_task(
        "Create school management login."
    )

    backend_revision_call = (
        backend.process_task.call_args_list[1]
    )

    assert (
        backend_revision_call.kwargs["frontend_plan"]
        == "Revised frontend plan"
    )

@pytest.mark.asyncio
async def test_frontend_revision_receives_existing_plan(
    setup_orchestrator,
):
    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.side_effect = [
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("PASSED"),
    ]

    await agent.process_task(
        "Create school management login."
    )

    frontend_revision_call = (
        frontend.process_task.call_args_list[1]
    )

    assert (
        frontend_revision_call.kwargs["current_plan"]
        == "Frontend plan"
    )

    assert frontend_revision_call.kwargs[
        "product_requirements"
    ] == "Product requirements"

@pytest.mark.asyncio
async def test_product_agent_not_revised_for_backend_only_issue(
    setup_orchestrator,
):
    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    validation.process_task.side_effect = [
        make_validation_result("NEEDS_REVISION"),
        make_validation_result("PASSED"),
    ]

    await agent.process_task(
        "Create school management login."
    )

    product.process_task.assert_awaited_once()


@pytest.mark.asyncio
async def test_product_agent_revised_for_product_issue(
    setup_orchestrator,
):
    agent, product, frontend, backend, validation = (
        setup_orchestrator
    )

    from app.schemas.validation import ValidationIssue

    first_result = make_validation_result(
        "NEEDS_REVISION"
    )

    first_result.critical_issues = [
        ValidationIssue(
            issue="Missing admission business requirement.",
            responsible_agent="Product",
            required_change="Define admission requirements.",
            priority="HIGH",
        )
    ]

    second_result = make_validation_result("PASSED")

    validation.process_task.side_effect = [
        first_result,
        second_result,
    ]

    await agent.process_task(
        "Create school management login."
    )

    assert product.process_task.await_count == 2

    revision_call = (
        product.process_task.call_args_list[1]
    )

    assert (
        revision_call.kwargs["existing_requirements"]
        == "Product requirements"
    )

    assert (
        "Define admission requirements."
        in revision_call.kwargs["revision_feedback"]
    )

def test_unknown_verdict_requires_human_review(
    setup_orchestrator,
):
    agent, *_ = setup_orchestrator

    assert (
        agent._resolve_final_status("UNKNOWN")
        == "NEEDS_HUMAN_REVIEW"
    )

@pytest.mark.asyncio
async def test_passed_plan_still_requires_human_approval(
    setup_orchestrator,
):
    agent, *_ = setup_orchestrator

    result = await agent.process_task(
        "Create school management login."
    )

    assert result["validation_status"] == "PASSED"
    assert result["approval_required"] is True
    assert result["coding_agent_enabled"] is False
    assert result["execution_engine_enabled"] is False