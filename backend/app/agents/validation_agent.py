
import json

from collections import Counter

from pydantic import ValidationError

from app.llm.ollama_client import ollama_client

from app.schemas.validation import ValidationResult


class ValidationAgentError(Exception):
    """Controlled validation agent failure."""


VALIDATION_SYSTEM_PROMPT = """
You are an independent Plan Validation Agent.

You validate technical plans.
You do not create features.
You do not authorize coding.
You do not approve implementation.

IMMUTABLE CONFIRMED DECISIONS:

- Only SUPER_ADMIN in Phase 1.
- Redis deferred to a later phase.
- Next.js frontend.
- FastAPI backend.
- PostgreSQL database.
- Planning-only workflow.
- Human approval before implementation.

YOUR RESPONSIBILITIES:

1. Check product requirement coverage.
2. Check frontend/backend consistency.
3. Check exact API methods and paths.
4. Check authentication and authorization design.
5. Check database design.
6. Check security and privacy.
7. Check infrastructure dependencies.
8. Check planning-only compliance.
9. Identify unsupported assumptions and claims.
10. Identify which agent must revise each issue.

API CONTRACT:

POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
GET /api/auth/me

SECURITY CHECKS:

- Passwords must not be stored in plaintext.
- Backend must enforce authorization.
- HttpOnly cookies cannot be read by JavaScript.
- Tokens must not be stored in localStorage or sessionStorage.
- Review CSRF, CORS, HTTPS and cookie attributes.
- Review refresh-token rotation and revocation.
- Do not claim security guarantees without evidence.

PLANNING-ONLY CHECKS:

- No source code or code snippets.
- No mock credentials.
- No claims of created files.
- No claims of executed tests.
- No unsupported production or compliance claims.

REVISION RULES:

- Address every deterministic validation finding.
- Do not ignore deterministic findings.
- Agents may revise their own technical plans.
- Agents cannot change confirmed product decisions.
- Do not silently resolve product conflicts.
- Identify human decisions that remain unresolved.

VERDICT RULES:

PASSED:
No unresolved technical issues or open questions.

PASS_WITH_OPEN_QUESTIONS:
No unresolved technical issues, but human decisions remain.

NEEDS_REVISION:
One or more correctable technical issues remain.

BLOCKED:
A critical issue explicitly requires human intervention.

IMPORTANT:

- A warning alone does not automatically require revision.
- An unresolved HIGH-priority warning cannot receive PASSED.
- MEDIUM and LOW warnings may remain informational.
- Do not claim an issue was resolved without evidence.
- Never authorize coding.
- Human approval is always required.
- Do not confuse acknowledging a finding with resolving it.

DETERMINISTIC FINDINGS:

Every supplied finding must be acknowledged exactly.

- Do not omit any finding.
- Do not add invented findings.
- Do not change the original finding text.
- Do not duplicate acknowledgements.
- Investigate whether each finding remains unresolved.
- Acknowledge findings even when they are resolved.

OUTPUT:

Return ONLY valid JSON matching the supplied JSON schema.
Do not use Markdown code fences.
"""


class ValidationAgent:

    async def process_task(
        self,
        task: str,
        product_requirements: str,
        frontend_plan: str,
        backend_plan: str,
        deterministic_findings: list[str],
        revision_round: int,
    ) -> ValidationResult:

        findings_text = (
            "\n".join(
                f"- {finding}"
                for finding in deterministic_findings
            )
            if deterministic_findings
            else "No deterministic validation findings."
        )

        user_prompt = f"""
ORIGINAL USER REQUEST:

{task}

PRODUCT REQUIREMENTS:

{product_requirements}

FRONTEND PLAN:

{frontend_plan}

BACKEND PLAN:

{backend_plan}

DETERMINISTIC VALIDATION FINDINGS:

{findings_text}

REVISION ROUND:

{revision_round}

REVIEW INSTRUCTIONS:

1. Review all plans independently.
2. Check all immutable confirmed decisions.
3. Check the exact API contract.
4. Check frontend/backend consistency.
5. Check security and authentication.
6. Check database and infrastructure design.
7. Check planning-only compliance.
8. Identify all missing requirements.
9. Identify unsupported technical claims.
10. Identify the responsible agent for every issue.
11. Distinguish correctable technical issues from
    issues requiring human intervention.

DETERMINISTIC FINDING INSTRUCTIONS:

- Acknowledge every supplied finding exactly.
- Preserve the original finding text.
- Include each finding exactly once.
- Do not invent additional findings.
- Investigate whether each finding remains unresolved.
- Do not assume resolution without supporting evidence.

VERDICT SELECTION:

PASSED:
No unresolved technical issues or open questions.

PASS_WITH_OPEN_QUESTIONS:
No unresolved technical issues, but human decisions remain.

NEEDS_REVISION:
Correctable technical issues remain.

BLOCKED:
A critical issue explicitly requires human intervention.

IMPORTANT:

Validation is not implementation approval.

Return your structured validation result.
"""

        try:

            raw_result = await ollama_client.generate(
                system_prompt=VALIDATION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_format=(
                    ValidationResult.model_json_schema()
                ),
            )

            if not isinstance(raw_result, str):
                raise ValidationAgentError(
                    "LLM returned a non-string response."
                )

            result = ValidationResult.model_validate_json(
                raw_result
            )

            # Strict deterministic finding verification.

            expected_findings = Counter(
                deterministic_findings
            )

            acknowledged_findings = Counter(
                result.deterministic_findings_checked
            )

            if expected_findings != acknowledged_findings:

                raise ValidationAgentError(
                    "Deterministic findings acknowledgement "
                    "mismatch. "
                    f"Expected: {dict(expected_findings)}. "
                    f"Received: {dict(acknowledged_findings)}."
                )

            return result

        except ValidationAgentError:
            raise

        except (ValidationError, json.JSONDecodeError) as exc:

            raise ValidationAgentError(
                f"Invalid validation response: {exc}"
            ) from exc

        except Exception as exc:

            raise ValidationAgentError(
                f"Validation agent execution failed: {exc}"
            ) from exc


validation_agent = ValidationAgent()
