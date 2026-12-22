
import pytest

from pydantic import ValidationError

from app.schemas.implementation import (
    ImplementationFile,
    ImplementationProposal,
)


def make_file(
    path="frontend/src/app/dashboard/page.tsx",
    action="create",
    content="export default function Dashboard() { return null; }",
):
    return ImplementationFile(
        path=path,
        action=action,
        description="Dashboard page",
        content=content,
    )


def make_proposal(files=None):
    return ImplementationProposal(
        plan_approval_id="plan-approval-123",
        summary="Implement dashboard",
        files=files or [make_file()],
    )


def test_valid_implementation_file():
    file = make_file()

    assert file.path.startswith("frontend/")
    assert file.action == "create"
    assert len(file.content_sha256) == 64


def test_content_hash_changes_when_content_changes():
    first = make_file(content="version one")
    second = make_file(content="version two")

    assert first.content_sha256 != second.content_sha256


def test_same_content_produces_same_hash():
    first = make_file(content="same content")
    second = make_file(content="same content")

    assert first.content_sha256 == second.content_sha256


@pytest.mark.parametrize(
    "path",
    [
        "../outside.txt",
        "/etc/passwd",
        "backend/app/main.py",
        "frontend/../backend/main.py",
        "frontend/.env",
        "frontend/.env.local",
        "frontend/.git/config",
        "frontend/node_modules/package.json",
        "frontend/.next/build.js",
        "frontend/.venv/config",
        "frontend/src/__pycache__/file.pyc",
        "frontend/src/lib/api.ts",
        "frontend/src/services/auth.service.ts",
    ],
)
def test_rejects_protected_or_unsafe_paths(path):
    with pytest.raises(ValidationError):
        make_file(path=path)


def test_rejects_backslash_path():
    with pytest.raises(ValidationError):
        make_file(path=r"frontend\src\app\page.tsx")


def test_rejects_empty_content():
    with pytest.raises(ValidationError):
        make_file(content="")


def test_rejects_invalid_action():
    with pytest.raises(ValidationError):
        make_file(action="delete")


def test_rejects_duplicate_paths_case_insensitively():
    with pytest.raises(ValidationError):
        make_proposal(
            files=[
                make_file(
                    path="frontend/src/App.tsx"
                ),
                make_file(
                    path="frontend/src/app.tsx"
                ),
            ]
        )


def test_proposal_hash_is_deterministic():
    first = make_proposal(
        files=[
            make_file(
                path="frontend/src/b.tsx",
                content="B",
            ),
            make_file(
                path="frontend/src/a.tsx",
                content="A",
            ),
        ]
    )

    second = make_proposal(
        files=[
            make_file(
                path="frontend/src/a.tsx",
                content="A",
            ),
            make_file(
                path="frontend/src/b.tsx",
                content="B",
            ),
        ]
    )

    assert first.proposal_sha256 == second.proposal_sha256


def test_proposal_hash_changes_when_content_changes():
    first = make_proposal(
        files=[make_file(content="original")]
    )

    second = make_proposal(
        files=[make_file(content="modified")]
    )

    assert first.proposal_sha256 != second.proposal_sha256


def test_proposal_hash_changes_when_action_changes():
    first = make_proposal(
        files=[make_file(action="create")]
    )

    second = make_proposal(
        files=[make_file(action="replace")]
    )

    assert first.proposal_sha256 != second.proposal_sha256


def test_proposal_hash_changes_when_plan_approval_changes():
    first = make_proposal()

    second = ImplementationProposal(
        plan_approval_id="different-plan",
        summary="Implement dashboard",
        files=[make_file()],
    )

    assert first.proposal_sha256 != second.proposal_sha256


def test_proposal_id_does_not_change_proposal_hash():
    first = make_proposal()
    second = ImplementationProposal(
        proposal_id="another-id",
        plan_approval_id=first.plan_approval_id,
        summary=first.summary,
        files=first.files,
    )

    assert first.proposal_sha256 == second.proposal_sha256


def test_proposal_rejects_extra_fields():
    with pytest.raises(ValidationError):
        ImplementationProposal(
            plan_approval_id="plan-123",
            summary="Test",
            files=[make_file()],
            unauthorized=True,
        )
