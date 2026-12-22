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

    # ---------------------------------------------------------
    # REVISION COUNT VALIDATION
    # ---------------------------------------------------------

    @staticmethod
    def _get_revision_count(
        state: OrchestratorState,
    ) -> int:

        revision_count = state.get(
            "revision_count",
            0,
        )

        if (
            not isinstance(revision_count, int)
            or isinstance(revision_count, bool)
            or revision_count < 0
        ):
            raise RuntimeError(
                "Invalid plan revision count."
            )

        return revision_count

    # ---------------------------------------------------------
    # PRODUCT AGENT
    # ---------------------------------------------------------

    async def run_product_agent(
        self,
        state: OrchestratorState,
    ):

        product_requirements = await product_agent.process_task(
            state["task"]
        )

        return {
            "product_requirements": product_requirements,
        }

    # ---------------------------------------------------------
    # FRONTEND AGENT
    # ---------------------------------------------------------

    async def run_frontend_agent(
        self,
        state: OrchestratorState,
    ):

        frontend_plan = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
        )

        return {
            "frontend_plan": frontend_plan,
        }

    # ---------------------------------------------------------
    # BACKEND AGENT
    # ---------------------------------------------------------

    async def run_backend_agent(
        self,
        state: OrchestratorState,
    ):

        backend_plan = await backend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
        )

        return {
            "backend_plan": backend_plan,
        }

    # ---------------------------------------------------------
    # DETERMINISTIC VALIDATION FINDINGS
    # ---------------------------------------------------------

    def _apply_deterministic_findings(
        self,
        validation_result: ValidationResult,
        deterministic_findings: list[str],
    ) -> ValidationResult:

        critical_issues = list(
            validation_result.critical_issues
        )

        warnings = list(
            validation_result.warnings
        )

        existing_issues = {
            item.issue.strip().casefold()
            for item in critical_issues + warnings
        }

        for finding in deterministic_findings:

            if not isinstance(finding, str):
                continue

            finding = finding.strip()

            if not finding:
                continue

            match = re.match(
                r"^(HIGH|MEDIUM|LOW):\s+"
                r"(Product|Frontend|Backend)\b",
                finding,
                re.IGNORECASE,
            )

            if not match:
                continue

            priority = match.group(1).upper()

            responsible_agent = (
                match.group(2).capitalize()
            )

            issue_key = finding.casefold()

            if issue_key in existing_issues:
                continue

            issue = ValidationIssue(
                issue=finding,
                responsible_agent=responsible_agent,
                required_change=(
                    "Review and resolve the deterministic "
                    "validation finding."
                ),
                priority=priority,
            )

            if priority == "HIGH":
                critical_issues.append(issue)

            else:
                warnings.append(issue)

            existing_issues.add(issue_key)

        updated_result = validation_result.model_copy(
            update={
                "critical_issues": critical_issues,
                "warnings": warnings,
            }
        )

        has_high_priority_issue = any(
            issue.priority.upper() == "HIGH"
            for issue in (
                critical_issues + warnings
            )
        )

        if (
            has_high_priority_issue
            and updated_result.verdict != "BLOCKED"
        ):

            updated_result = updated_result.model_copy(
                update={
                    "verdict": "NEEDS_REVISION",
                }
            )

        return updated_result

    # ---------------------------------------------------------
    # VALIDATION AGENT
    # ---------------------------------------------------------

    async def run_validation_agent(
        self,
        state: OrchestratorState,
    ):

        revision_count = self._get_revision_count(
            state
        )

        deterministic_findings = validate_plans(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
        )

        # Normalize deterministic findings.

        deterministic_findings = [
            finding.strip()
            for finding in deterministic_findings
            if isinstance(finding, str)
            and finding.strip()
        ]

        # Run structured validation.

        validation_result = await validation_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
            frontend_plan=state["frontend_plan"],
            backend_plan=state["backend_plan"],
            deterministic_findings=deterministic_findings,
            revision_round=revision_count,
        )

        # Merge deterministic and AI validation results.

        validation_result = self._apply_deterministic_findings(
            validation_result=validation_result,
            deterministic_findings=deterministic_findings,
        )

        # Generate structured validation report.

        validation_report = validation_result.model_dump_json(
            indent=2
        )

        revision_required = (
            validation_result.verdict == "NEEDS_REVISION"
        )

        return {
            "validation_result": validation_result,
            "validation_report": validation_report,
            "deterministic_findings": deterministic_findings,
            "revision_required": revision_required,
            "validation_completed": True,
            "validation_status": validation_result.verdict,
        }

    # ---------------------------------------------------------
    # PRODUCT ISSUE DETECTION
    # ---------------------------------------------------------

    def _get_product_revision_feedback(
        self,
        state: OrchestratorState,
    ) -> str:

        validation_result = state["validation_result"]

        product_issues = []

        seen_issues = set()

        all_issues = (
            validation_result.critical_issues
            + validation_result.warnings
        )

        # Collect structured Product Agent issues.

        for issue in all_issues:

            if (
                not isinstance(issue.responsible_agent, str)
                or issue.responsible_agent.strip().lower()
                != "product"
            ):
                continue

            issue_key = issue.issue.strip().casefold()

            if issue_key in seen_issues:
                continue

            seen_issues.add(issue_key)

            product_issues.append(
                f"""
Priority: {issue.priority}

Issue: {issue.issue}

Required change: {issue.required_change}
"""
            )

        # Collect deterministic Product Agent findings.

        for finding in state.get(
            "deterministic_findings",
            [],
        ):

            if not isinstance(finding, str):
                continue

            finding = finding.strip()

            match = re.match(
                r"^(HIGH|MEDIUM|LOW):\s+Product\b",
                finding,
                re.IGNORECASE,
            )

            if not match:
                continue

            issue_key = finding.casefold()

            if issue_key in seen_issues:
                continue

            seen_issues.add(issue_key)

            product_issues.append(finding)

        return "\n".join(product_issues)

    # ---------------------------------------------------------
    # PLAN REVISION
    # ---------------------------------------------------------

    async def revise_plans(
        self,
        state: OrchestratorState,
    ):

        current_revision_count = self._get_revision_count(
            state
        )

        if current_revision_count >= MAX_REVISION_ROUNDS:
            raise RuntimeError(
                "Maximum plan revision rounds exceeded."
            )

        revision_count = current_revision_count + 1

        deterministic_findings = state.get(
            "deterministic_findings",
            [],
        )

        feedback = f"""
REVISION ROUND: {revision_count}

DETERMINISTIC FINDINGS:

{chr(10).join(deterministic_findings)}

STRUCTURED VALIDATION REPORT:

{state["validation_report"]}

INSTRUCTIONS:

1. Resolve all HIGH-priority issues.
2. Resolve applicable MEDIUM-priority issues where possible.
3. Do not change confirmed product decisions.
4. Do not introduce deferred technologies or features.
5. Maintain consistency between frontend and backend plans.
6. Preserve valid existing requirements and decisions.
7. This is a planning-only workflow.
8. Do not create or execute source files.
9. Do not authorize implementation.
10. Preserve all valid existing work.
"""

        # -----------------------------------------------------
        # PRODUCT REVISION
        # -----------------------------------------------------

        revised_product_requirements = (
            state["product_requirements"]
        )

        product_feedback = (
            self._get_product_revision_feedback(state)
        )

        if product_feedback.strip():

            product_revision_feedback = f"""
PRODUCT AGENT REVISION REQUIRED

REVISION ROUND: {revision_count}

PRODUCT-SPECIFIC VALIDATION FEEDBACK:

{product_feedback}

INSTRUCTIONS:

1. Address the Product Agent issues listed above.
2. Preserve all valid existing requirements.
3. Do not change confirmed product decisions.
4. Do not introduce deferred technologies or features.
5. Keep the requirements consistent with the original task.
6. Do not create source code.
7. This is a planning-only revision.
"""

            revised_product_requirements = (
                await product_agent.process_task(
                    task=state["task"],
                    existing_requirements=(
                        state["product_requirements"]
                    ),
                    revision_feedback=(
                        product_revision_feedback
                    ),
                )
            )

        # -----------------------------------------------------
        # FRONTEND REVISION
        # -----------------------------------------------------

        frontend_revision = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=revised_product_requirements,
            current_plan=state["frontend_plan"],
            revision_feedback=feedback,
        )

        # -----------------------------------------------------
        # BACKEND REVISION
        # -----------------------------------------------------

        backend_revision = await backend_agent.process_task(
            task=state["task"],
            product_requirements=revised_product_requirements,
            frontend_plan=frontend_revision,
            current_plan=state["backend_plan"],
            revision_feedback=feedback,
        )

        return {
            "product_requirements": (
                revised_product_requirements
            ),
            "frontend_plan": frontend_revision,
            "backend_plan": backend_revision,
            "revision_count": revision_count,
            "validation_completed": False,
        }

    # ---------------------------------------------------------
    # VALIDATION ROUTER
    # ---------------------------------------------------------

    def route_after_validation(
        self,
        state: OrchestratorState,
    ) -> str:

        validation_result = state["validation_result"]

        revision_count = self._get_revision_count(
            state
        )

        # BLOCKED results cannot enter revision automatically.

        if validation_result.verdict == "BLOCKED":
            return "combine_results"

        # Allow controlled revision rounds.

        if (
            validation_result.verdict == "NEEDS_REVISION"
            and revision_count < MAX_REVISION_ROUNDS
        ):
            return "revise_plans"

        # Includes exhausted revision rounds.

        return "combine_results"

    # ---------------------------------------------------------
    # FINAL STATUS RESOLUTION
    # ---------------------------------------------------------

    def _resolve_final_status(
        self,
        verdict: str,
    ) -> str:

        if verdict == "BLOCKED":
            return "BLOCKED"

        if verdict == "NEEDS_REVISION":
            return "NEEDS_HUMAN_REVIEW"

        if verdict == "PASS_WITH_OPEN_QUESTIONS":
            return "PASS_WITH_OPEN_QUESTIONS"

        if verdict in ("PASS", "PASSED"):
            return "PASSED"

        # Fail-safe: unknown verdicts must never
        # accidentally become successful results.

        return "NEEDS_HUMAN_REVIEW"

    # ---------------------------------------------------------
    # FINAL RESULT
    # ---------------------------------------------------------

    async def combine_results(
        self,
        state: OrchestratorState,
    ):

        validation_result = state["validation_result"]

        verdict = validation_result.verdict

        final_status = self._resolve_final_status(
            verdict
        )

        revision_count = self._get_revision_count(
            state
        )

        plan = f"""
=========================================================
AGENTIC AI SCHOOL MANAGEMENT SYSTEM

MASTER AGENT FINAL PLAN
=========================================================

TASK:

{state["task"]}


FINAL STATUS:

{final_status}


ARCHITECTURE DECISIONS:

1. SUPER_ADMIN is the only confirmed initial admin role.
2. Redis is deferred.
3. Frontend: Next.js.
4. Backend: Python / FastAPI.
5. Database: PostgreSQL.
6. Planning and validation only.
7. Human approval is mandatory before implementation.


PRODUCT REQUIREMENTS:

{state["product_requirements"]}


FRONTEND PLAN:

{state["frontend_plan"]}


BACKEND PLAN:

{state["backend_plan"]}


DETERMINISTIC VALIDATION FINDINGS:

{chr(10).join(state.get("deterministic_findings", []))}


STRUCTURED VALIDATION:

{state["validation_report"]}


REVISION ROUNDS:

{revision_count}


EXECUTION POLICY:

- Coding Agent is not activated.
- Execution Engine is not activated.
- No source files are created or modified.
- No shell commands are executed.
- No deployment is performed.
- Explicit human approval is required before implementation.


=========================================================
END OF MASTER AGENT PLAN
=========================================================
"""

        return {
            "plan": plan,
            "validation_status": final_status,
            "validation_completed": True,
        }

    # ---------------------------------------------------------
    # LANGGRAPH WORKFLOW
    # ---------------------------------------------------------

    def build_graph(self):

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

        # Revalidate revised plans.

        workflow.add_edge(
            "revise_plans",
            "validation_agent",
        )

        # Final workflow termination.

        workflow.add_edge(
            "combine_results",
            END,
        )

        return workflow.compile()

    # ---------------------------------------------------------
    # PUBLIC TASK ENTRY POINT
    # ---------------------------------------------------------

    async def process_task(
        self,
        task: str,
    ):

        if not isinstance(task, str) or not task.strip():
            raise ValueError(
                "Task must be a non-empty string."
            )

        graph = self.build_graph()

        initial_state: OrchestratorState = {
            "task": task.strip(),
            "revision_count": 0,
            "revision_required": False,
            "validation_completed": False,
        }

        result = await graph.ainvoke(initial_state)

        final_status = result["validation_status"]

        human_review_required = (
            final_status != "PASSED"
        )

        return {
            "agent": "master_orchestrator",
            "mode": "planning_and_validation_only",

            "task": task.strip(),

            "status": final_status,

            "approval_required": True,
            "human_review_required": human_review_required,

            "validation_completed": result[
                "validation_completed"
            ],

            "validation_status": final_status,

            "revision_rounds": result.get(
                "revision_count",
                0,
            ),

            "plan": result["plan"],

            "validation": result["validation_report"],

            "coding_agent_enabled": False,
            "execution_engine_enabled": False,
        }


orchestrator_agent = OrchestratorAgent()