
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
    """Split text into reasonably independent statements."""

    return [
        part.strip()
        for part in re.split(r"[\n;]+", text)
        if part.strip()
    ]


def _is_negated(statement: str) -> bool:
    return bool(NEGATION_PATTERN.search(statement))


def _is_explicitly_excluded(statement: str) -> bool:
    return _is_negated(statement) or bool(
        re.search(
            r"\b("
            r"defer(?:red)?|"
            r"exclude(?:d)?|"
            r"out of scope|"
            r"future phase|"
            r"later phase"
            r")\b",
            statement,
            re.IGNORECASE,
        )
    )


def _add_finding(
    findings: list[str],
    message: str,
) -> None:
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

    for agent_name, plan in plans.items():

        if "```" in plan:
            _add_finding(
                findings,
                f"HIGH: {agent_name} agent included code fences. "
                "Planning agents must return plans only.",
            )
            continue

        code_patterns = [
            r"^\s*(?:def|class|async\s+def)\s+\w+",
            r"^\s*(?:import|from)\s+[\w.]+",
            r"^\s*(?:const|let|var)\s+\w+\s*=",
            r"^\s*(?:function)\s+\w+\s*\(",
            r"^\s*return\s+[A-Za-z_]\w*\s*\(",
        ]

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

    for statement in _sentences(frontend_plan):

        storage_mentioned = re.search(
            r"\b(localstorage|sessionstorage)\b",
            statement,
            re.IGNORECASE,
        )

        if not storage_mentioned:
            continue

        token_mentioned = re.search(
            r"\b("
            r"token|tokens|"
            r"access token|"
            r"refresh token|"
            r"authentication data|"
            r"auth credentials"
            r")\b",
            statement,
            re.IGNORECASE,
        )

        if not token_mentioned:
            continue

        if _is_negated(statement):
            continue

        if re.search(
            r"\b("
            r"store|save|persist|"
            r"write|keep|"
            r"use|retrieve"
            r")\b",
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
            r"\b("
            r"read|access|get|retrieve|"
            r"extract|fetch"
            r")\b",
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

            if re.search(
                r"\b("
                r"use|add|install|introduce|"
                r"require|implement|"
                r"depend on|integrate|"
                r"configure|deploy"
                r")\b.*\bredis\b|"
                r"\bredis\b.*\b("
                r"will be used|"
                r"is required|"
                r"must be installed|"
                r"will be integrated"
                r")\b",
                statement,
                re.IGNORECASE,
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

    for statement in _sentences(backend_plan):

        if not re.search(
            r"\bnext\.?js\b",
            statement,
            re.IGNORECASE,
        ):
            continue

        if _is_explicitly_excluded(statement):
            continue

        if re.search(
            r"\b("
            r"backend|server|API implementation|"
            r"API server"
            r")\b.*\bnext\.?js\b|"
            r"\bnext\.?js\b.*\b("
            r"backend|API server|"
            r"server implementation"
            r")\b",
            statement,
            re.IGNORECASE,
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

    findings: list[str] = []

    plans = {
        "Product": product_requirements,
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
