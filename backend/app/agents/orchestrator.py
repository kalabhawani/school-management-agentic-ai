
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.product_agent import product_agent
from app.agents.frontend_agent import frontend_agent


# 1. Define shared LangGraph state

class OrchestratorState(TypedDict, total=False):

    task: str

    product_requirements: str

    frontend_plan: str

    plan: str


# 2. Orchestrator Agent

class OrchestratorAgent:

    def __init__(self):

        self.graph = self._build_graph()

    # 3. Product Agent Node

    async def run_product_agent(self, state: OrchestratorState):

        result = await product_agent.process_task(
            state["task"]
        )

        return {
            "product_requirements": result
        }

    # 4. Frontend Agent Node

    async def run_frontend_agent(self, state: OrchestratorState):

        result = await frontend_agent.process_task(
            task=state["task"],
            product_requirements=state["product_requirements"],
        )

        return {
            "frontend_plan": result
        }

    # 5. Combine Agent Results

    def combine_results(self, state: OrchestratorState):

        final_plan = f"""
SCHOOL MANAGEMENT SYSTEM
MULTI-AGENT DEVELOPMENT PLAN

========================================

ORIGINAL USER REQUEST

{state["task"]}


========================================

PRODUCT AGENT REQUIREMENTS

{state["product_requirements"]}


========================================

FRONTEND AGENT IMPLEMENTATION PLAN

{state["frontend_plan"]}


========================================

EXECUTION STATUS

Planning completed.

No source files were created or modified.

Human approval is required before implementation.
"""

        return {
            "plan": final_plan
        }

    # 6. Build LangGraph

    def _build_graph(self):

        workflow = StateGraph(OrchestratorState)

        workflow.add_node(
            "product_agent",
            self.run_product_agent
        )

        workflow.add_node(
            "frontend_agent",
            self.run_frontend_agent
        )

        workflow.add_node(
            "combine_results",
            self.combine_results
        )

        workflow.add_edge(
            START,
            "product_agent"
        )

        workflow.add_edge(
            "product_agent",
            "frontend_agent"
        )

        workflow.add_edge(
            "frontend_agent",
            "combine_results"
        )

        workflow.add_edge(
            "combine_results",
            END
        )

        return workflow.compile()

    # 7. Execute workflow

    async def process_task(self, task: str):

        initial_state = {
            "task": task
        }

        result = await self.graph.ainvoke(
            initial_state
        )

        return {
            "agent": "orchestrator",
            "mode": "planning_only",
            "task": task,
            "approval_required": True,
            "plan": result["plan"],
        }


orchestrator_agent = OrchestratorAgent()
