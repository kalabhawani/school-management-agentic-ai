
import re

from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.product_agent import product_agent
from app.agents.frontend_agent import frontend_agent
from app.agents.backend_agent import backend_agent
from app.agents.validation_agent import validation_agent
from app.agents.plan_checks import validate_plans

from app.schemas.validation import (
    ValidationIssue,
    ValidationResult,
)


MAX_REVISION_ROUNDS = 2


class OrchestratorState(TypedDict, total=False):

    task: str

    product_requirements: str
    frontend_plan: str
    backend_plan: str

    validation_result: ValidationResult
    validation_report: str
    deterministic_findings: list[str]

    revision_count: int
    revision_required: bool
    validation_completed: bool

    validation_status: str
    plan: str


class OrchestratorAgent:

    def __init__(self):

        self.graph = self._build_graph()

    # --------------------------------------------------
    # PRODUCT AGENT
    # --------------------------------------------------

    async def run_product_agent(self, state: OrchestratorState):

        result = await product_agent.process_task(
            state["task"]
        )

        return {
            "product_requirements": result
        }

    # --------------------------------------------------
    # FRONTEND AGENT
    # --------------------------------------------------

    async def run_frontend_agent(self, state: OrchestratorState):

        result = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
        )

        return {
            "frontend_plan": result
        }

    # --------------------------------------------------
    # BACKEND AGENT
    # --------------------------------------------------

    async def run_backend_agent(self, state: OrchestratorState):

        result = await backend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
        )

        return {
            "backend_plan": result
        }

    # --------------------------------------------------
    # DETERMINISTIC FINDINGS
    # --------------------------------------------------

    @staticmethod
    def _apply_deterministic_findings(
        validation_result: ValidationResult,
        findings: list[str],
    ) -> ValidationResult:

        result_data = validation_result.model_dump()

        for finding in findings:

            match = re.match(
                r"^(HIGH|MEDIUM|LOW):\s+(Product|Frontend|Backend)\b",
                finding.strip(),
                re.IGNORECASE,
            )

            if not match:

                raise ValueError(
                    f"Unrecognized deterministic finding: {finding}"
                )

            priority = match.group(1).upper()

            responsible_agent = match.group(2).capitalize()

            issue = ValidationIssue(
                issue=finding,
                responsible_agent=responsible_agent,
                required_change=(
                    "Resolve this finding in the responsible agent's plan."
                ),
                priority=priority,
            )

            target = (
                result_data["critical_issues"]
                if priority == "HIGH"
                else result_data["warnings"]
            )

            # Prevent duplicate findings.

            if not any(
                item["issue"] == finding
                for item in target
            ):

                target.append(issue.model_dump())

        # Deterministic HIGH findings cannot be overridden
        # by the LLM validation verdict.

        has_high_findings = any(
            finding.strip().upper().startswith("HIGH:")
            for finding in findings
        )

        if (
            has_high_findings
            and result_data["verdict"] != "BLOCKED"
        ):

            result_data["verdict"] = "NEEDS_REVISION"

        return ValidationResult.model_validate(result_data)

    # --------------------------------------------------
    # VALIDATION AGENT
    # --------------------------------------------------

    async def run_validation_agent(self, state: OrchestratorState):

        # Step 1: Run deterministic checks first.

        findings = validate_plans(
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
        )

        revision_round = state.get("revision_count", 0)

        # Step 2: Run AI-based validation.

        validation_result = await validation_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
            deterministic_findings=findings,
            revision_round=revision_round,
        )

        # Step 3: Merge deterministic findings into
        # the structured validation result.

        validation_result = self._apply_deterministic_findings(
            validation_result=validation_result,
            findings=findings,
        )

        verdict = validation_result.verdict

        # Step 4: Determine whether revision is required.

        # BLOCKED is terminal and must never enter
        # the revision loop.

        if verdict == "BLOCKED":

            revision_required = False

        else:

            revision_required = (
                verdict == "NEEDS_REVISION"
            )

        # Step 5: Return updated workflow state.

        return {
            "validation_result": validation_result,

            "validation_report": validation_result.model_dump_json(
                indent=2
            ),

            "deterministic_findings": findings,

            "revision_required": revision_required,

            "validation_completed": True,
        }

    # --------------------------------------------------
    # REVISION AGENTS
    # --------------------------------------------------

    async def revise_plans(self, state: OrchestratorState):

        revision_count = state.get("revision_count", 0) + 1

        feedback = f"""
REVISION ROUND: {revision_count}

DETERMINISTIC FINDINGS:

{chr(10).join(state.get("deterministic_findings", []))}

STRUCTURED VALIDATION REPORT:

{state["validation_report"]}

INSTRUCTIONS:

1. Resolve all HIGH-priority issues.

2. Resolve applicable MEDIUM-priority issues where possible.

3. Do not change confirmed product decisions.

4. Do not introduce deferred technologies or features.

5. Maintain consistency between frontend and backend plans.

6. This is a planning-only workflow.

7. Do not create or execute source files.

8. Do not authorize implementation.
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

            "validation_completed": False,
        }

    # --------------------------------------------------
    # VALIDATION ROUTER
    # --------------------------------------------------

    def route_after_validation(self, state: OrchestratorState):

        validation_result = state["validation_result"]

        # BLOCKED means stop immediately.

        if validation_result.verdict == "BLOCKED":

            return "combine_results"

        revision_count = state.get("revision_count", 0)

        # Allow a maximum of two revision rounds.

        if (
            state.get("revision_required", False)
            and revision_count < MAX_REVISION_ROUNDS
        ):

            return "revise_plans"

        return "combine_results"

    # --------------------------------------------------
    # COMBINE FINAL RESULTS
    # --------------------------------------------------

    def combine_results(self, state: OrchestratorState):

        validation_result = state["validation_result"]

        verdict = validation_result.verdict

        revision_count = state.get("revision_count", 0)

        # Determine final workflow status.

        if verdict == "BLOCKED":

            validation_status = "BLOCKED"

        elif verdict == "NEEDS_REVISION":

            validation_status = "NEEDS_HUMAN_REVIEW"

        elif verdict == "PASS_WITH_OPEN_QUESTIONS":

            validation_status = "PASS_WITH_OPEN_QUESTIONS"

        else:

            validation_status = "PASSED"

        findings_text = (
            chr(10).join(
                state.get("deterministic_findings", [])
            )
            or "No deterministic findings."
        )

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

{findings_text}

==================================================
STRUCTURED VALIDATION RESULT
==================================================

{validation_result.model_dump_json(indent=2)}

==================================================
REVISION SUMMARY
==================================================

Revision rounds completed: {revision_count}

Maximum revision rounds: {MAX_REVISION_ROUNDS}

Validator verdict: {verdict}

Final workflow status: {validation_status}

==================================================
EXECUTION STATUS
==================================================

Planning and validation only.

No source files were created or modified by these agents.

No Coding Agent was executed.

No Execution Engine was executed.

Human approval is required before implementation.

The validation report is AI-generated and must be reviewed
by a human.

Confirmed product decisions cannot be changed by agents.

==================================================
APPROVAL REQUIREMENT
==================================================

Implementation is not authorized automatically.

A human must review and explicitly approve the plan
before any implementation workflow is started.

"""

        return {
            "plan": final_plan,

            "validation_status": validation_status,
        }

    # --------------------------------------------------
    # LANGGRAPH WORKFLOW
    # --------------------------------------------------

    def _build_graph(self):

        workflow = StateGraph(OrchestratorState)

        # Register agents.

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

        # Initial workflow.

        workflow.add_edge(
            START,
            "product_agent",
        )

        workflow.add_edge(
            "product_agent",
            "frontend_agent",
        )

        workflow.add_edge(
            "frontend_agent",
            "backend_agent",
        )

        workflow.add_edge(
            "backend_agent",
            "validation_agent",
        )

        # Conditional validation routing.

        workflow.add_conditional_edges(
            "validation_agent",
            self.route_after_validation,
            {
                "revise_plans": "revise_plans",

                "combine_results": "combine_results",
            },
        )

        # Revalidate after revision.

        workflow.add_edge(
            "revise_plans",
            "validation_agent",
        )

        # Finish workflow.

        workflow.add_edge(
            "combine_results",
            END,
        )

        return workflow.compile()

    # --------------------------------------------------
    # PUBLIC ENTRY POINT
    # --------------------------------------------------

    async def process_task(self, task: str):

        initial_state = {
            "task": task,

            "revision_count": 0,

            "revision_required": False,

            "validation_completed": False,
        }

        result = await self.graph.ainvoke(
            initial_state
        )

        return {
            "agent": "orchestrator",

            "mode": "planning_and_validation_only",

            "task": task,

            "approval_required": True,

            "human_review_required": True,

            "validation_completed": result.get(
                "validation_completed",
                False,
            ),

            "validation_status": result["validation_status"],

            "revision_rounds": result.get(
                "revision_count",
                0,
            ),

            "plan": result["plan"],

            "validation": result["validation_result"].model_dump(),

            "coding_agent_enabled": False,
        }


# --------------------------------------------------
# ORCHESTRATOR INSTANCE
# --------------------------------------------------

orchestrator_agent = OrchestratorAgent()
