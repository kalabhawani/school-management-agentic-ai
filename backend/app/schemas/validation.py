
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


ValidationVerdict = Literal[
    "PASSED",
    "PASS_WITH_OPEN_QUESTIONS",
    "NEEDS_REVISION",
    "BLOCKED",
]

ResponsibleAgent = Literal[
    "Product",
    "Frontend",
    "Backend",
    "Human",
]

Priority = Literal[
    "HIGH",
    "MEDIUM",
    "LOW",
]


class ValidationIssue(BaseModel):

    model_config = ConfigDict(extra="forbid")

    issue: str = Field(min_length=1)
    responsible_agent: ResponsibleAgent
    required_change: str = Field(min_length=1)
    priority: Priority


class ValidationResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    verdict: ValidationVerdict

    confirmed_decisions_checked: list[str] = Field(
        default_factory=list
    )

    scope_violations: list[str] = Field(
        default_factory=list
    )

    critical_issues: list[ValidationIssue] = Field(
        default_factory=list
    )

    warnings: list[ValidationIssue] = Field(
        default_factory=list
    )

    open_questions: list[str] = Field(
        default_factory=list
    )

    missing_requirements: list[str] = Field(
        default_factory=list
    )

    unsupported_claims: list[str] = Field(
        default_factory=list
    )

    readiness_recommendation: str = Field(
        min_length=1
    )

    deterministic_findings_checked: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_verdict_consistency(self):

        high_priority_warnings = [
            warning
            for warning in self.warnings
            if warning.priority == "HIGH"
        ]

        technical_issues = (
            bool(self.critical_issues)
            or bool(self.scope_violations)
            or bool(self.missing_requirements)
            or bool(self.unsupported_claims)
            or bool(high_priority_warnings)
        )

        if self.verdict == "PASSED":

            if technical_issues or self.open_questions:
                raise ValueError(
                    "PASSED cannot contain unresolved "
                    "technical issues or open questions."
                )

        elif self.verdict == "PASS_WITH_OPEN_QUESTIONS":

            if technical_issues:
                raise ValueError(
                    "PASS_WITH_OPEN_QUESTIONS cannot "
                    "contain unresolved technical issues."
                )

            if not self.open_questions:
                raise ValueError(
                    "PASS_WITH_OPEN_QUESTIONS requires "
                    "at least one open question."
                )

        elif self.verdict == "NEEDS_REVISION":

            if not technical_issues:
                raise ValueError(
                    "NEEDS_REVISION requires at least "
                    "one correctable technical issue."
                )

        elif self.verdict == "BLOCKED":

            human_blockers = [
                issue
                for issue in self.critical_issues
                if issue.responsible_agent == "Human"
            ]

            if not human_blockers:
                raise ValueError(
                    "BLOCKED requires at least one "
                    "critical issue requiring human "
                    "intervention."
                )

        return self
