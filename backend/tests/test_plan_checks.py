
import pytest

from app.agents.plan_checks import validate_plans


REQUIRED_ENDPOINTS = """
POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
GET /api/auth/me
"""


def run_validation(
    frontend_extra: str = "",
    backend_extra: str = "",
):
    frontend_plan = REQUIRED_ENDPOINTS + "\n" + frontend_extra
    backend_plan = REQUIRED_ENDPOINTS + "\n" + backend_extra

    return validate_plans(
        product_requirements="School management application",
        frontend_plan=frontend_plan,
        backend_plan=backend_plan,
    )


def test_valid_plans_return_no_findings():
    findings = run_validation(
        frontend_extra=(
            "Use React and Next.js for the frontend.\n"
            "Use HttpOnly cookies for authentication.\n"
            "Call FastAPI endpoints for authentication."
        ),
        backend_extra=(
            "Use FastAPI for backend implementation.\n"
            "Use PostgreSQL for persistent storage."
        ),
    )

    assert findings == []


# API CONTRACT TESTS

@pytest.mark.parametrize(
    "endpoint",
    [
        "POST /api/auth/login",
        "POST /api/auth/refresh",
        "POST /api/auth/logout",
        "GET /api/auth/me",
    ],
)
def test_missing_frontend_endpoint_is_detected(endpoint):
    frontend = REQUIRED_ENDPOINTS.replace(endpoint, "")

    findings = validate_plans(
        "School management application",
        frontend,
        REQUIRED_ENDPOINTS,
    )

    assert any(
        "Frontend plan is missing the required endpoint" in finding
        and endpoint in finding
        for finding in findings
    )


@pytest.mark.parametrize(
    "endpoint",
    [
        "POST /api/auth/login",
        "POST /api/auth/refresh",
        "POST /api/auth/logout",
        "GET /api/auth/me",
    ],
)
def test_missing_backend_endpoint_is_detected(endpoint):
    backend = REQUIRED_ENDPOINTS.replace(endpoint, "")

    findings = validate_plans(
        "School management application",
        REQUIRED_ENDPOINTS,
        backend,
    )

    assert any(
        "Backend plan is missing the required endpoint" in finding
        and endpoint in finding
        for finding in findings
    )


# PLANNING-ONLY TESTS

@pytest.mark.parametrize(
    "code",
    [
        "def login_user():",
        "class AuthenticationService:",
        "async def authenticate():",
        "import os",
        "from pathlib import Path",
        "const accessToken = 'abc'",
        "let user = {}",
        "var result = true",
        "function authenticate() {",
        "return authenticate()",
    ],
)
def test_source_code_in_plans_is_rejected(code):
    findings = run_validation(frontend_extra=code)

    assert any(
        "planning agents must return plans only" in finding.lower()
        for finding in findings
    )


def test_code_fences_are_rejected():
    findings = run_validation(
        frontend_extra="```python\nprint('hello')\n```"
    )

    assert any(
        "included code fences" in finding
        for finding in findings
    )


def test_normal_technical_description_is_allowed():
    findings = run_validation(
        frontend_extra=(
            "The authentication service will call the login API.\n"
            "The UI will display validation errors."
        )
    )

    assert not any(
        "source code" in finding.lower()
        or "code fences" in finding.lower()
        for finding in findings
    )


# UNSAFE TOKEN STORAGE TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "Store access tokens in localStorage.",
        "Save refresh tokens in sessionStorage.",
        "Persist authentication data in localStorage.",
        "Keep auth credentials in sessionStorage.",
        "Retrieve tokens from localStorage.",
    ],
)
def test_unsafe_token_storage_is_detected(statement):
    findings = run_validation(frontend_extra=statement)

    assert any(
        "authentication tokens" in finding
        for finding in findings
    )


@pytest.mark.parametrize(
    "statement",
    [
        "Do not store tokens in localStorage.",
        "Never save access tokens in sessionStorage.",
        "Avoid storing authentication data in localStorage.",
        "Tokens must not be persisted in sessionStorage.",
    ],
)
def test_safe_token_storage_statements_are_allowed(statement):
    findings = run_validation(frontend_extra=statement)

    assert not any(
        "authentication tokens" in finding
        for finding in findings
    )


# HTTPONLY COOKIE TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "Read HttpOnly cookies using document.cookie.",
        "Access HttpOnly cookies through document.cookie.",
        "Retrieve HttpOnly cookies using document.cookie.",
        "Extract HttpOnly cookies from document.cookie.",
    ],
)
def test_httponly_cookie_access_is_detected(statement):
    findings = run_validation(frontend_extra=statement)

    assert any(
        "HttpOnly cookie" in finding
        for finding in findings
    )


def test_httponly_cookie_negative_statement_is_allowed():
    findings = run_validation(
        frontend_extra=(
            "HttpOnly cookies cannot be read by document.cookie."
        )
    )

    assert not any(
        "HttpOnly cookie" in finding
        for finding in findings
    )


def test_httponly_cookie_without_document_cookie_is_allowed():
    findings = run_validation(
        frontend_extra=(
            "HttpOnly cookies are used for authentication."
        )
    )

    assert not any(
        "HttpOnly cookie" in finding
        for finding in findings
    )


# MOCK AUTHENTICATION TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "Use mock-access-token for authentication.",
        "Use mock-refresh-token for authentication.",
        "password === 'password123'",
        "username === 'admin'",
        "password: 'password123'",
    ],
)
def test_mock_authentication_is_detected(statement):
    findings = run_validation(frontend_extra=statement)

    assert any(
        "mock credentials" in finding
        for finding in findings
    )


def test_normal_authentication_description_is_allowed():
    findings = run_validation(
        frontend_extra=(
            "Authenticate users through FastAPI login endpoints."
        )
    )

    assert not any(
        "mock credentials" in finding
        for finding in findings
    )


# REDIS SCOPE TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "Use Redis for session management.",
        "Install Redis for caching.",
        "Integrate Redis into the authentication service.",
        "Redis will be used for session management.",
        "Redis is required for authentication.",
        "Redis must be installed.",
    ],
)
def test_redis_introduction_is_detected(statement):
    findings = run_validation(backend_extra=statement)

    assert any(
        "introduce Redis into Phase 1" in finding
        for finding in findings
    )


@pytest.mark.parametrize(
    "statement",
    [
        "Redis is excluded from Phase 1.",
        "Redis is out of scope.",
        "Redis is deferred to a future phase.",
        "Do not introduce Redis.",
        "Redis will be considered in a later phase.",
    ],
)
def test_explicit_redis_exclusion_is_allowed(statement):
    findings = run_validation(backend_extra=statement)

    assert not any(
        "introduce Redis into Phase 1" in finding
        for finding in findings
    )


# UNSUPPORTED CLAIM TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "The application is production-ready.",
        "The system is fully compliant.",
        "The application is guaranteed secure.",
        "The application is 100% secure.",
        "The project has 100% test coverage.",
    ],
)
def test_unsupported_claims_are_detected(statement):
    findings = run_validation(backend_extra=statement)

    assert any(
        "unsupported production" in finding
        for finding in findings
    )


@pytest.mark.parametrize(
    "statement",
    [
        "The application is not production-ready.",
        "The system is not fully compliant.",
        "The application is not guaranteed secure.",
    ],
)
def test_negated_unsupported_claims_are_allowed(statement):
    findings = run_validation(backend_extra=statement)

    assert not any(
        "unsupported production" in finding
        for finding in findings
    )


# BACKEND TECHNOLOGY TESTS

@pytest.mark.parametrize(
    "statement",
    [
        "Use Next.js for backend implementation.",
        "Next.js will be the backend server.",
        "Next.js will implement the API server.",
        "Use Next.js API routes for backend endpoints.",
    ],
)
def test_nextjs_backend_implementation_is_detected(statement):
    findings = run_validation(backend_extra=statement)

    assert any(
        "replace FastAPI with Next.js" in finding
        for finding in findings
    )


@pytest.mark.parametrize(
    "statement",
    [
        "Next.js is excluded from backend implementation.",
        "Next.js backend is out of scope.",
        "Next.js will not replace FastAPI.",
    ],
)
def test_explicit_nextjs_backend_exclusion_is_allowed(statement):
    findings = run_validation(backend_extra=statement)

    assert not any(
        "replace FastAPI with Next.js" in finding
        for finding in findings
    )


# FINDING DEDUPLICATION

def test_duplicate_findings_are_not_returned():
    findings = run_validation(
        frontend_extra=(
            "Use mock-access-token for authentication.\n"
            "Use mock-refresh-token for authentication."
        )
    )

    assert findings.count(
        "HIGH: Frontend plan contains obvious "
        "mock credentials or hardcoded authentication."
    ) == 1
