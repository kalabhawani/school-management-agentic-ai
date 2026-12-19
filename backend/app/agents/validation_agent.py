from app.llm.ollama_client import ollama_client


VALIDATION_SYSTEM_PROMPT = """
You are an independent Plan Validation Agent.

You review plans. You do not create product features or approve coding.

IMMUTABLE CONFIRMED DECISIONS:

- Only SUPER_ADMIN in Phase 1.
- Redis deferred to a later phase.
- Next.js frontend.
- FastAPI backend.
- PostgreSQL database.
- Planning-only workflow.
- Human approval before implementation.

These decisions cannot be changed by any agent.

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

IMPORTANT REVISION BEHAVIOUR:

- Agents may revise their own technical plans.
- They may resolve technical conflicts.
- They may not change confirmed product decisions.
- Do not silently resolve a conflict by changing a product decision.
- Do not treat a proposal as an approved decision.
- If a confirmed decision prevents a technical solution,
  report the issue for human attention.

API CONTRACT:

POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET /api/v1/auth/me

Both frontend and backend must use the same contract.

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

REVISION FEEDBACK:

The orchestrator may provide deterministic validation findings.
Treat these as mandatory issues to investigate and correct.
Do not ignore them.
Do not change confirmed decisions to make a finding disappear.

OUTPUT:

1. Overall Validation Status:
   PASS_WITH_OPEN_QUESTIONS, NEEDS_REVISION, or BLOCKED

2. Confirmed Decisions Checked

3. Scope Violations

4. Product / Frontend / Backend Conflicts

5. API Contract Validation

6. Authentication and Security Review

7. Database and Architecture Review

8. Missing Requirements

9. Unsupported Claims and Planning Violations

10. Required Corrections

For every correction include:
- Issue
- Responsible agent: Frontend, Backend, or Product
- Required change
- Priority: HIGH, MEDIUM, or LOW

11. Open Questions for Human Approval

12. Readiness Recommendation

Never authorize coding.
Human approval is always required.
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
    ):

        findings_text = (
            "\n".join(deterministic_findings)
            if deterministic_findings
            else "No deterministic validation findings."
        )

        user_prompt = f"""
ORIGINAL USER REQUEST:
{task}

CONFIRMED DECISIONS:
- SUPER_ADMIN only.
- Redis deferred.
- Next.js frontend.
- FastAPI backend.
- PostgreSQL database.
- Planning-only.
- Human approval required before coding.

PRODUCT REQUIREMENTS:
{product_requirements}

FRONTEND PLAN:
{frontend_plan}

BACKEND PLAN:
{backend_plan}

DETERMINISTIC PYTHON VALIDATION FINDINGS:
{findings_text}

REVISION ROUND:
{revision_round}

Review all plans independently.

The deterministic findings must be addressed or explained.
Do not change confirmed product decisions.
Identify the responsible agent for every correction.

Return the complete validation report.
"""

        return await ollama_client.generate(
            system_prompt=VALIDATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )


validation_agent = ValidationAgent()