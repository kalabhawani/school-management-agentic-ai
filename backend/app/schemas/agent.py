
from pydantic import BaseModel, Field


class AgentTaskRequest(BaseModel):
    task: str = Field(
        min_length=5,
        max_length=5000,
    )


class AgentTaskResponse(BaseModel):
    agent: str
    mode: str
    task: str
    approval_required: bool
    plan: str
