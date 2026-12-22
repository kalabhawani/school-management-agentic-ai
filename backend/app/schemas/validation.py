from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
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


# These decisions are immutable for Phase 1.
# Other agents should import this constant instead of
# maintaining separate copies.

CONFIRMED_DECISIONS = (
    "SUPER_ADMIN only",
    "Redis deferred",
    "Next.js frontend",
    "FastAPI backend",
    "PostgreSQL database",
    "Planning-only workflow",
    "Human approval required",
)


class ValidationIssue(BaseModel):

    model_config = ConfigDict(extra="forbid")

    issue: str = Field(min_length=1)

    responsible_agent: ResponsibleAgent

    required_change: str = Field(min_length=1)

    priority: Priority

    @field_validator("issue", "required_change")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "Issue and required_change cannot be blank."
            )
        return value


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

    @field_validator(
        "confirmed_decisions_checked",
        "scope_violations",
        "open_questions",
        "missing_requirements",
        "unsupported_claims",
        "deterministic_findings_checked",
    )
    @classmethod
    def validate_text_lists(
        cls,
        values: list[str],
    ) -> list[str]:
        for value in values:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "List entries must contain non-empty text."
                )
        return values

    @field_validator("readiness_recommendation")
    @classmethod
    def validate_recommendation(
        cls,
        value: str,
    ) -> str:
        if not value.strip():
            raise ValueError(
                "Readiness recommendation cannot be blank."
            )
        return value

    @model_validator(mode="after")
    def validate_verdict_consistency(self):

        # Every critical issue must have HIGH priority.
        if any(
            issue.priority != "HIGH"
            for issue in self.critical_issues
        ):
            raise ValueError(
                "All critical issues must have HIGH priority."
            )

        # Human-owned issues are decision blockers, not work
        # that technical agents can resolve autonomously.
        human_critical_issues = [
            issue
            for issue in self.critical_issues
            if issue.responsible_agent == "Human"
        ]

        human_warnings = [
            issue
            for issue in self.warnings
            if issue.responsible_agent == "Human"
        ]

        if human_warnings:
            raise ValueError(
                "Human-owned issues must be critical issues, "
                "not warnings."
            )

        technical_issues = (
            bool(self.critical_issues)
            or bool(self.scope_violations)
            or bool(self.missing_requirements)
            or bool(self.unsupported_claims)
            or any(
                warning.priority == "HIGH"
                for warning in self.warnings
            )
        )

        # PASSED
        if self.verdict == "PASSED":
            if technical_issues or self.open_questions:
                raise ValueError(
                    "PASSED cannot contain unresolved "
                    "technical issues or open questions."
                )

        # PASS_WITH_OPEN_QUESTIONS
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

        # NEEDS_REVISION
        elif self.verdict == "NEEDS_REVISION":
            if not technical_issues:
                raise ValueError(
                    "NEEDS_REVISION requires at least "
                    "one correctable technical issue."
                )

            if human_critical_issues:
                raise ValueError(
                    "NEEDS_REVISION cannot contain critical "
                    "issues requiring human intervention. Use BLOCKED."
                )

        # BLOCKED
        elif (
            self.verdict == "BLOCKED"
            and not human_critical_issues
        ):
            raise ValueError(
                "BLOCKED requires at least one "
                "critical issue assigned to Human."
            )

        # Normalize issue descriptions for duplicate checks.
        critical_issue_texts = [
            issue.issue.strip().casefold()
            for issue in self.critical_issues
        ]

        warning_issue_texts = [
            issue.issue.strip().casefold()
            for issue in self.warnings
        ]

        if len(critical_issue_texts) != len(
            set(critical_issue_texts)
        ):
            raise ValueError(
                "Duplicate issues are not allowed "
                "within critical_issues."
            )

        if len(warning_issue_texts) != len(
            set(warning_issue_texts)
        ):
            raise ValueError(
                "Duplicate issues are not allowed "
                "within warnings."
            )

        duplicated_issues = (
            set(critical_issue_texts)
            & set(warning_issue_texts)
        )

        if duplicated_issues:
            raise ValueError(
                "An issue cannot appear in both critical_issues "
                "and warnings."
            )

        return self
