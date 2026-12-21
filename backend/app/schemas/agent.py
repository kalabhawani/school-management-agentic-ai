
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.validation import ValidationResult


class AgentTaskRequest(BaseModel):
    task: str = Field(
        min_length=5,
        max_length=5000,
    )


class AgentTaskResponse(BaseModel):
    agent: str
    mode: str
    task: str

    # Human approval is always required in planning-only mode.
    approval_required: bool = True
    human_review_required: bool = True

    validation_completed: bool
    validation_status: Literal[
        "PASSED",
        "PASS_WITH_OPEN_QUESTIONS",
        "NEEDS_REVISION",
        "NEEDS_HUMAN_REVIEW",
        "BLOCKED",
    ]

    revision_rounds: int
    plan: str

    # Structured validation output from the Validation Agent.
    validation: ValidationResult

    # Coding and execution remain disabled.
    coding_agent_enabled: bool = False
