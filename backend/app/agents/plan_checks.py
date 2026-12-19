import re


REQUIRED_ENDPOINTS = [
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/logout"),
    ("GET", "/api/v1/auth/me"),
]


def _is_explicitly_excluded(line: str) -> bool:
    return bool(
        re.search(
            r"\b(no|not|never|exclude|excluded|defer|deferred|without|"
            r"out of scope|future phase)\b",
            line,
            re.IGNORECASE,
        )
    )


def validate_plans(
    product_requirements: str,
    frontend_plan: str,
    backend_plan: str,
) -> list[str]:

    findings = []

    plans = {
        "Product": product_requirements,
        "Frontend": frontend_plan,
        "Backend": backend_plan,
    }

    # 1. Check required API contract in frontend and backend.
    for agent_name in ["Frontend", "Backend"]:
        plan = plans[agent_name]

        for method, path in REQUIRED_ENDPOINTS:
            pattern = rf"\b{method}\s+{re.escape(path)}\b"

            if not re.search(pattern, plan, re.IGNORECASE):
                findings.append(
                    f"HIGH: {agent_name} plan is missing "
                    f"the required endpoint {method} {path}."
                )

    # 2. Check for source code in planning output.
    for agent_name, plan in plans.items():
        if "```" in plan:
            findings.append(
                f"HIGH: {agent_name} agent included code fences. "
                "Planning agents must return plans only."
            )

    # 3. Check for unsafe token storage in frontend.
    frontend_lower = frontend_plan.lower()

    if (
        "localstorage" in frontend_lower
        or "sessionstorage" in frontend_lower
    ):
        findings.append(
            "HIGH: Frontend plan proposes browser storage for "
            "authentication data. Do not store tokens in "
            "localStorage or sessionStorage."
        )

    if (
        "httponly" in frontend_lower
        and "document.cookie" in frontend_lower
    ):
        findings.append(
            "HIGH: Frontend plan combines HttpOnly cookies "
            "with JavaScript document.cookie access. "
            "JavaScript cannot read HttpOnly cookies."
        )

    # 4. Check for obvious mock authentication.
    mock_patterns = [
        r"mock-access-token",
        r"mock-refresh-token",
        r"password\s*===\s*['\"]password123['\"]",
        r"username\s*===\s*['\"]admin['\"]",
    ]

    for pattern in mock_patterns:
        if re.search(pattern, frontend_plan, re.IGNORECASE):
            findings.append(
                "HIGH: Frontend plan contains mock credentials "
                "or hardcoded authentication."
            )
            break

    # 5. Check for Redis being actively proposed.
    # Explicit exclusions and future-phase mentions are allowed.
    for agent_name, plan in plans.items():
        for line in plan.splitlines():
            if "redis" not in line.lower():
                continue

            if _is_explicitly_excluded(line):
                continue

            if re.search(
                r"\b(use|add|install|introduce|require|"
                r"implement|depend on)\b.*\bredis\b",
                line,
                re.IGNORECASE,
            ):
                findings.append(
                    f"HIGH: {agent_name} plan appears to introduce "
                    "Redis into Phase 1."
                )
                break

    # 6. Check for unsupported production/compliance claims.
    claim_patterns = [
        r"production[- ]ready",
        r"fully compliant",
        r"guaranteed secure",
        r"100%\s*secure",
        r"100%\s*test coverage",
    ]

    for agent_name, plan in plans.items():
        for pattern in claim_patterns:
            if re.search(pattern, plan, re.IGNORECASE):
                findings.append(
                    f"MEDIUM: {agent_name} plan contains an "
                    f"unsupported claim matching '{pattern}'."
                )
                break

    # 7. Check for backend technology drift.
    if re.search(
        r"backend implementation.*next\.?js|"
        r"backend using next\.?js|"
        r"next\.?js backend",
        backend_plan,
        re.IGNORECASE,
    ):
        findings.append(
            "HIGH: Backend plan appears to replace FastAPI "
            "with Next.js."
        )

    return findings