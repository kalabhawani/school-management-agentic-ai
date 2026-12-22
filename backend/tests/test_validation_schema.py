
import pytest
from pydantic import ValidationError

from app.schemas.validation import (
    CONFIRMED_DECISIONS,
    ValidationResult,
)


def valid_result(**overrides):
    data = {
        "verdict": "PASSED",
        "confirmed_decisions_checked": list(
            CONFIRMED_DECISIONS
        ),
        "deterministic_findings_checked": [],
        "scope_violations": [],
        "critical_issues": [],
        "warnings": [],
        "open_questions": [],
        "missing_requirements": [],
        "unsupported_claims": [],
        "readiness_recommendation": "Ready for review.",
    }
    data.update(overrides)
    return data


def test_valid_passed_result():
    result = ValidationResult.model_validate(valid_result())
    assert result.verdict == "PASSED"


def test_passed_rejects_open_questions():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(
                open_questions=["Human decision required."]
            )
        )


def test_pass_with_open_questions_requires_question():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(
                verdict="PASS_WITH_OPEN_QUESTIONS"
            )
        )


def test_needs_revision_requires_technical_issue():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(verdict="NEEDS_REVISION")
        )


def test_blocked_requires_human_critical_issue():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(verdict="BLOCKED")
        )


def test_blocked_accepts_human_critical_issue():
    result = valid_result(
        verdict="BLOCKED",
        critical_issues=[
            {
                "issue": "Human decision required.",
                "responsible_agent": "Human",
                "required_change": "Resolve the decision.",
                "priority": "HIGH",
            }
        ],
    )
    validated = ValidationResult.model_validate(result)
    assert validated.verdict == "BLOCKED"


def test_high_warning_prevents_passed():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(
                warnings=[
                    {
                        "issue": "Unresolved security concern.",
                        "responsible_agent": "Backend",
                        "required_change": "Review security design.",
                        "priority": "HIGH",
                    }
                ]
            )
        )


def test_medium_warning_allows_passed():
    result = ValidationResult.model_validate(
        valid_result(
            warnings=[
                {
                    "issue": "Optional optimization.",
                    "responsible_agent": "Frontend",
                    "required_change": "Consider optimization.",
                    "priority": "MEDIUM",
                }
            ]
        )
    )
    assert result.verdict == "PASSED"


def test_duplicate_critical_and_warning_rejected():
    issue = "Missing authorization check."

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(
                verdict="NEEDS_REVISION",
                critical_issues=[
                    {
                        "issue": issue,
                        "responsible_agent": "Backend",
                        "required_change": "Add authorization.",
                        "priority": "HIGH",
                    }
                ],
                warnings=[
                    {
                        "issue": issue,
                        "responsible_agent": "Backend",
                        "required_change": "Review authorization.",
                        "priority": "MEDIUM",
                    }
                ],
            )
        )


def test_extra_fields_rejected():
    data = valid_result()
    data["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(data)


def test_blank_recommendation_rejected():
    with pytest.raises(ValidationError):
        ValidationResult.model_validate(
            valid_result(readiness_recommendation="   ")
        )


def test_invalid_responsible_agent_rejected():
    result = valid_result(
        verdict="NEEDS_REVISION",
        critical_issues=[
            {
                "issue": "Missing API authorization.",
                "responsible_agent": "Unknown",
                "required_change": "Add authorization.",
                "priority": "HIGH",
            }
        ],
    )

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(result)


def test_critical_issue_requires_high_priority():
    data = valid_result(
        verdict="NEEDS_REVISION",
        critical_issues=[
            {
                "issue": "Missing authorization.",
                "responsible_agent": "Backend",
                "required_change": "Add authorization.",
                "priority": "MEDIUM",
            }
        ],
    )

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(data)


def test_duplicate_critical_issues_rejected():
    issue = {
        "issue": "Missing authorization.",
        "responsible_agent": "Backend",
        "required_change": "Add authorization.",
        "priority": "HIGH",
    }

    data = valid_result(
        verdict="NEEDS_REVISION",
        critical_issues=[issue, issue],
    )

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(data)


def test_duplicate_warnings_rejected():
    warning = {
        "issue": "Optional optimization.",
        "responsible_agent": "Frontend",
        "required_change": "Consider optimization.",
        "priority": "MEDIUM",
    }

    data = valid_result(
        warnings=[warning, warning],
    )

    with pytest.raises(ValidationError):
        ValidationResult.model_validate(data)
