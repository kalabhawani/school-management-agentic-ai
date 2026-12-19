import re
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.product_agent import product_agent
from app.agents.frontend_agent import frontend_agent
from app.agents.backend_agent import backend_agent
from app.agents.validation_agent import validation_agent
from app.agents.plan_checks import validate_plans


MAX_REVISION_ROUNDS = 2


class OrchestratorState(TypedDict, total=False):

    task: str
    product_requirements: str
    frontend_plan: str
    backend_plan: str

    validation_report: str
    deterministic_findings: list[str]

    revision_count: int
    revision_required: bool

    plan: str
    validation_status: str


class OrchestratorAgent:

    def __init__(self):
        self.graph = self._build_graph()

    async def run_product_agent(self, state: OrchestratorState):

        result = await product_agent.process_task(
            state["task"]
        )

        return {
            "product_requirements": result
        }

    async def run_frontend_agent(self, state: OrchestratorState):

        result = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
        )

        return {
            "frontend_plan": result
        }

    async def run_backend_agent(self, state: OrchestratorState):

        result = await backend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
        )

        return {
            "backend_plan": result
        }

    async def run_validation_agent(self, state: OrchestratorState):

        findings = validate_plans(
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
        )

        revision_round = state.get("revision_count", 0)

        report = await validation_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
            deterministic_findings=findings,
            revision_round=revision_round,
        )

        # Deterministic findings take priority.
        revision_required = bool(findings)

        # Also respect the AI validator's explicit verdict.
        if re.search(
            r"\b(NEEDS_REVISION|BLOCKED)\b",
            report,
            re.IGNORECASE,
        ):
            revision_required = True

        if re.search(
            r"critical failure|final verdict.{0,40}\bfail",
            report,
            re.IGNORECASE,
        ):
            revision_required = True

        if re.search(
            r"\bPASS_WITH_OPEN_QUESTIONS\b",
            report,
            re.IGNORECASE,
        ) and not findings:
            revision_required = False

        return {
            "validation_report": report,
            "deterministic_findings": findings,
            "revision_required": revision_required,
        }

    async def revise_plans(self, state: OrchestratorState):

        revision_count = state.get("revision_count", 0) + 1

        feedback = f"""
REVISION ROUND: {revision_count}

DETERMINISTIC FINDINGS:
{chr(10).join(state.get("deterministic_findings", []))}

VALIDATION REPORT:
{state["validation_report"]}

Revise the technical plans to resolve these issues.

Do not change confirmed product decisions.
"""

        # Frontend revises its plan first.
        frontend_revision = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            revision_feedback=feedback,
        )

        # Backend receives the revised frontend plan.
        backend_revision = await backend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=frontend_revision,
            revision_feedback=feedback,
        )

        return {
            "frontend_plan": frontend_revision,
            "backend_plan": backend_revision,
            "revision_count": revision_count,
        }

    def route_after_validation(self, state: OrchestratorState):

        revision_count = state.get("revision_count", 0)

        if (
            state.get("revision_required", False)
            and revision_count < MAX_REVISION_ROUNDS
        ):
            return "revise_plans"

        return "combine_results"

    def combine_results(self, state: OrchestratorState):

        if state.get("revision_required", False):
            validation_status = "NEEDS_HUMAN_REVIEW"
        elif re.search(
            r"\bBLOCKED\b",
            state["validation_report"],
            re.IGNORECASE,
        ):
            validation_status = "BLOCKED"
        else:
            validation_status = "PASS_WITH_OPEN_QUESTIONS"

        final_plan = f"""
SCHOOL MANAGEMENT SYSTEM
MULTI-AGENT PLANNING AND VALIDATION REPORT

==================================================
ORIGINAL USER REQUEST
==================================================

{state["task"]}

==================================================
CONFIRMED PHASE 1 DECISIONS
==================================================

- Application role: SUPER_ADMIN only.
- Redis: Deferred to a later phase.
- Frontend: Next.js.
- Backend: FastAPI.
- Database: PostgreSQL.
- Workflow: Planning and validation only.
- Human approval: Required before implementation.

==================================================
PRODUCT AGENT REQUIREMENTS
==================================================

{state["product_requirements"]}

==================================================
FRONTEND AGENT PLAN
==================================================

{state["frontend_plan"]}

==================================================
BACKEND AGENT PLAN
==================================================

{state["backend_plan"]}

==================================================
DETERMINISTIC VALIDATION FINDINGS
==================================================

{chr(10).join(state.get("deterministic_findings", [])) or "No findings."}

==================================================
FINAL VALIDATION REPORT
==================================================

{state["validation_report"]}

==================================================
REVISION SUMMARY
==================================================

Revision rounds completed: {state.get("revision_count", 0)}

Validation status: {validation_status}

==================================================
EXECUTION STATUS
==================================================

Planning and validation only.

No source files were created or modified by these agents.

No Coding Agent was executed.

Human approval is required before implementation.

The validation report is AI-generated and must be reviewed
by a human.

Confirmed product decisions cannot be changed by agents.
"""

        return {
            "plan": final_plan,
            "validation_status": validation_status,
        }

    def _build_graph(self):

        workflow = StateGraph(OrchestratorState)

        workflow.add_node(
            "product_agent",
            self.run_product_agent,
        )

        workflow.add_node(
            "frontend_agent",
            self.run_frontend_agent,
        )

        workflow.add_node(
            "backend_agent",
            self.run_backend_agent,
        )

        workflow.add_node(
            "validation_agent",
            self.run_validation_agent,
        )

        workflow.add_node(
            "revise_plans",
            self.revise_plans,
        )

        workflow.add_node(
            "combine_results",
            self.combine_results,
        )

        workflow.add_edge(START, "product_agent")
        workflow.add_edge("product_agent", "frontend_agent")
        workflow.add_edge("frontend_agent", "backend_agent")
        workflow.add_edge("backend_agent", "validation_agent")

        workflow.add_conditional_edges(
            "validation_agent",
            self.route_after_validation,
            {
                "revise_plans": "revise_plans",
                "combine_results": "combine_results",
            },
        )

        workflow.add_edge("revise_plans", "validation_agent")
        workflow.add_edge("combine_results", END)

        return workflow.compile()

    async def process_task(self, task: str):

        initial_state = {
            "task": task,
            "revision_count": 0,
        }

        result = await self.graph.ainvoke(initial_state)

        return {
            "agent": "orchestrator",
            "mode": "planning_and_validation_only",
            "task": task,
            "approval_required": True,
            "validation_completed": True,
            "validation_status": result["validation_status"],
            "revision_rounds": result.get("revision_count", 0),
            "plan": result["plan"],
        }


orchestrator_agent = OrchestratorAgent()