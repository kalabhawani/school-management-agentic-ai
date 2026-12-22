
import re

REQUIRED_ENDPOINTS = [
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/refresh"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/auth/me"),
]


NEGATION_PATTERN = re.compile(
    r"\b("
    r"no|not|never|without|"
    r"prohibit(?:ed)?|"
    r"avoid|"
    r"cannot|can't|"
    r"must not|should not|"
    r"mustn't|shouldn't|"
    r"do not|don't"
    r")\b",
    re.IGNORECASE,
)


def _sentences(text: str) -> list[str]:
    """Split text into reasonably independent statements and clauses."""

    parts = re.split(
        r"[\n;]+|(?<=[.!?])\s+|"
        r"\s+\b(?:but|however|whereas|nevertheless)\b\s+",
        text,
        flags=re.IGNORECASE,
    )

    return [
        part.strip()
        for part in parts
        if part.strip()
    ]


def _is_negated(statement: str) -> bool:
    return bool(NEGATION_PATTERN.search(statement))


def _is_explicitly_excluded(statement: str) -> bool:
    exclusion_patterns = [
        r"\bdefer(?:red)?\b",
        r"\bexclude(?:d)?\b",
        r"\bout of scope\b",
        r"\bfuture phase\b",
        r"\blater phase\b",
        r"\bnot part of phase\s*1\b",
        r"\bphase\s*1\s+exclusion\b",
    ]

    return (
        _is_negated(statement)
        or any(
            re.search(
                pattern,
                statement,
                re.IGNORECASE,
            )
            for pattern in exclusion_patterns
        )
    )


def _add_finding(
    findings: list[str],
    message: str,
) -> None:
    """Add a finding only once."""

    if message not in findings:
        findings.append(message)


def _check_api_contract(
    findings: list[str],
    plans: dict[str, str],
) -> None:

    for agent_name in ("Frontend", "Backend"):

        plan = plans[agent_name]

        for method, path in REQUIRED_ENDPOINTS:

            pattern = (
                rf"(?<![A-Z]){method}\s+"
                rf"{re.escape(path)}"
                rf"(?![A-Za-z0-9_-])"
            )

            if not re.search(
                pattern,
                plan,
                re.IGNORECASE,
            ):
                _add_finding(
                    findings,
                    f"HIGH: {agent_name} plan is missing "
                    f"the required endpoint {method} {path}.",
                )


def _check_planning_only(
    findings: list[str],
    plans: dict[str, str],
) -> None:

    code_patterns = [
        r"^\s*(?:def|class|async\s+def)\s+\w+",
        r"^\s*(?:import|from)\s+[\w.]+",
        r"^\s*(?:const|let|var)\s+\w+\s*=",
        r"^\s*(?:function)\s+\w+\s*\(",
        r"^\s*return\s+[A-Za-z_]\w*\s*\(",
    ]

    for agent_name, plan in plans.items():

        if "```" in plan:
            _add_finding(
                findings,
                f"HIGH: {agent_name} agent included code fences. "
                "Planning agents must return plans only.",
            )
            continue

        for pattern in code_patterns:

            if re.search(
                pattern,
                plan,
                re.IGNORECASE | re.MULTILINE,
            ):
                _add_finding(
                    findings,
                    f"HIGH: {agent_name} agent appears to "
                    "include source code. Planning agents "
                    "must return plans only.",
                )
                break


def _check_unsafe_token_storage(
    findings: list[str],
    frontend_plan: str,
) -> None:

    storage_pattern = (
        r"\b(localstorage|sessionstorage)\b"
    )

    token_pattern = (
        r"\b("
        r"token|tokens|"
        r"access token|"
        r"refresh token|"
        r"authentication data|"
        r"auth credentials"
        r")\b"
    )

    action_pattern = (
        r"\b("
        r"store|save|persist|"
        r"write|keep|"
        r"use|retrieve"
        r")\b"
    )

    for statement in _sentences(frontend_plan):

        if not re.search(
            storage_pattern,
            statement,
            re.IGNORECASE,
        ):
            continue

        if not re.search(
            token_pattern,
            statement,
            re.IGNORECASE,
        ):
            continue

        if _is_negated(statement):
            continue

        if re.search(
            action_pattern,
            statement,
            re.IGNORECASE,
        ):
            _add_finding(
                findings,
                "HIGH: Frontend plan appears to store "
                "authentication tokens in localStorage "
                "or sessionStorage.",
            )


def _check_httponly_usage(
    findings: list[str],
    frontend_plan: str,
) -> None:

    action_pattern = (
        r"\b("
        r"read|access|get|retrieve|"
        r"extract|fetch"
        r")\b"
    )

    for statement in _sentences(frontend_plan):

        if not re.search(
            r"\bhttponly\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        if not re.search(
            r"\bdocument\.cookie\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        if _is_negated(statement):
            continue

        if re.search(
            action_pattern,
            statement,
            re.IGNORECASE,
        ):
            _add_finding(
                findings,
                "HIGH: Frontend plan appears to access "
                "an HttpOnly cookie through JavaScript. "
                "HttpOnly cookies cannot be read by "
                "document.cookie.",
            )


def _check_mock_authentication(
    findings: list[str],
    frontend_plan: str,
) -> None:

    mock_patterns = [
        r"\bmock-access-token\b",
        r"\bmock-refresh-token\b",
        r"""password\s*===?\s*['"]password123['"]""",
        r"""username\s*===?\s*['"]admin['"]""",
        r"""password\s*:\s*['"]password123['"]""",
    ]

    for pattern in mock_patterns:

        if re.search(
            pattern,
            frontend_plan,
            re.IGNORECASE,
        ):
            _add_finding(
                findings,
                "HIGH: Frontend plan contains obvious "
                "mock credentials or hardcoded authentication.",
            )
            break


def _check_redis_scope(
    findings: list[str],
    plans: dict[str, str],
) -> None:

    redis_action_patterns = [
        # Action before Redis.
        (
            r"\b("
            r"use|add|install|introduce|"
            r"require|implement|"
            r"depend on|integrate|"
            r"configure|deploy|"
            r"adopt|enable|"
            r"set up|"
            r"should use|"
            r"must use|"
            r"need to use|"
            r"needs to use"
            r")\b.*\bredis\b"
        ),

        # Redis before action.
        (
            r"\bredis\b.*\b("
            r"will be used|"
            r"should be used|"
            r"must be used|"
            r"needs to be used|"
            r"need to be used|"
            r"needs to be installed|"
            r"should be installed|"
            r"must be installed|"
            r"is required|"
            r"will be integrated|"
            r"should be integrated|"
            r"will be configured|"
            r"should be configured|"
            r"will be deployed"
            r")\b"
        ),

        # Redis explicitly proposed for a purpose.
        (
            r"\bredis\b.*\b("
            r"for caching|"
            r"for session management|"
            r"for authentication|"
            r"as a cache|"
            r"as session storage"
            r")\b"
        ),
    ]

    for agent_name, plan in plans.items():

        for statement in _sentences(plan):

            if not re.search(
                r"\bredis\b",
                statement,
                re.IGNORECASE,
            ):
                continue

            if _is_explicitly_excluded(statement):
                continue

            if any(
                re.search(
                    pattern,
                    statement,
                    re.IGNORECASE,
                )
                for pattern in redis_action_patterns
            ):
                _add_finding(
                    findings,
                    f"HIGH: {agent_name} plan appears to "
                    "introduce Redis into Phase 1.",
                )
                break


def _check_unsupported_claims(
    findings: list[str],
    plans: dict[str, str],
) -> None:

    claim_patterns = [
        r"\bproduction[- ]ready\b",
        r"\bfully compliant\b",
        r"\bguaranteed secure\b",
        r"\b100%\s+secure\b",
        r"\b100%\s+test coverage\b",
    ]

    for agent_name, plan in plans.items():

        for statement in _sentences(plan):

            if _is_negated(statement):
                continue

            for pattern in claim_patterns:

                if re.search(
                    pattern,
                    statement,
                    re.IGNORECASE,
                ):
                    _add_finding(
                        findings,
                        f"MEDIUM: {agent_name} plan contains "
                        "an unsupported production, security "
                        "or compliance claim.",
                    )
                    break


def _check_backend_technology(
    findings: list[str],
    backend_plan: str,
) -> None:

    backend_patterns = [
        # Next.js assigned backend responsibility.
        (
            r"\bnext\.?js\b.*\b("
            r"backend implementation|"
            r"backend server|"
            r"API server|"
            r"server implementation|"
            r"backend endpoints"
            r")\b"
        ),

        # Backend responsibility assigned to Next.js.
        (
            r"\b("
            r"backend implementation|"
            r"backend server|"
            r"API server|"
            r"server implementation"
            r")\b.*\bnext\.?js\b"
        ),

        # Next.js API routes and route handlers.
        (
            r"\bnext\.?js\b.*\b("
            r"API routes?|"
            r"route handlers?|"
            r"API endpoints?"
            r")\b"
        ),

        # Explicit technology assignment.
        (
            r"\b("
            r"use|implement|build|"
            r"replace|run|"
            r"configure|deploy"
            r")\b.*\bnext\.?js\b.*\b("
            r"backend|server|API"
            r")\b"
        ),

        # Next.js described as the backend.
        (
            r"\bnext\.?js\b.*\b("
            r"will|should|must|"
            r"can|is|acts as"
            r")\b.*\b("
            r"backend|server|API server"
            r")\b"
        ),
    ]

    for statement in _sentences(backend_plan):

        if not re.search(
            r"\bnext\.?js\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        if _is_explicitly_excluded(statement):
            continue

        if any(
            re.search(
                pattern,
                statement,
                re.IGNORECASE,
            )
            for pattern in backend_patterns
        ):
            _add_finding(
                findings,
                "HIGH: Backend plan appears to replace "
                "FastAPI with Next.js.",
            )
            break


def validate_plans(
    product_requirements: str,
    frontend_plan: str,
    backend_plan: str,
) -> list[str]:
    """
    Validate frontend and backend plans against project constraints.

    Returns a list of findings. An empty list means no configured
    validation rule was triggered; it does not guarantee security.
    """

    findings: list[str] = []

    plans = {
        "Frontend": frontend_plan,
        "Backend": backend_plan,
    }

    _check_api_contract(findings, plans)

    _check_planning_only(findings, plans)

    _check_unsafe_token_storage(
        findings,
        frontend_plan,
    )

    _check_httponly_usage(
        findings,
        frontend_plan,
    )

    _check_mock_authentication(
        findings,
        frontend_plan,
    )

    _check_redis_scope(findings, plans)

    _check_unsupported_claims(findings, plans)

    _check_backend_technology(
        findings,
        backend_plan,
    )

    return findings
