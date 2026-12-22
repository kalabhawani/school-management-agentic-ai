
import logging

from fastapi import APIRouter, HTTPException

from app.agents.orchestrator import orchestrator_agent
from app.schemas.agent import (
    AgentTaskRequest,
    AgentTaskResponse,
)

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/agent",
    tags=["AI Agents"],
)


@router.get("/status")
async def agent_status():
    return {
        "agent": "orchestrator",
        "status": "ready",
        "mode": "planning_and_validation_only",
        "coding_agent_enabled": False,
    }


@router.post(
    "/run",
    response_model=AgentTaskResponse,
)
async def run_agent(request: AgentTaskRequest):
    try:
        return await orchestrator_agent.process_task(
            request.task
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Unexpected error while processing agent task."
        )

        raise HTTPException(
            status_code=503,
            detail="The AI agent service is temporarily unavailable.",
        ) from None
