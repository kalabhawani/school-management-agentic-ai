
from fastapi import APIRouter, HTTPException

from app.agents.orchestrator import orchestrator_agent
from app.schemas.agent import (
    AgentTaskRequest,
    AgentTaskResponse,
)

router = APIRouter(
    prefix="/api/agent",
    tags=["AI Agents"],
)


@router.get("/status")
async def agent_status():
    return {
        "agent": "orchestrator",
        "status": "ready",
        "mode": "planning_only",
    }


@router.post("/run", response_model=AgentTaskResponse)
async def run_agent(request: AgentTaskRequest):
    try:
        return await orchestrator_agent.process_task(
            request.task
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        )
