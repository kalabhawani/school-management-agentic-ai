
import pytest

from app.agents.execution_engine import ExecutionEngine
from app.agents.approval_gate import approval_gate


# --------------------------------------------------
# FIXTURES
# --------------------------------------------------

@pytest.fixture
def engine(tmp_path):

    instance = ExecutionEngine()

    instance.project_root = tmp_path
    instance.backup_root = tmp_path / ".agent_backups"

    (tmp_path / "frontend").mkdir()

    return instance


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def make_response(files):

    return {
        "summary": "Execution engine test",
        "files": files,
        "test_plan": ["Verify generated files"],
        "assumptions": [],
    }


def make_file(path, action, content):

    return {
        "path": path,
        "action": action,
        "description": "Test file",
        "content": content,
    }


def create_approved_plan():

    return """
    Approved test implementation.

    Scope: Frontend only.
    Authorization: Human approved.
    """


def create_approval(approved_plan=None):

    if approved_plan is None:
        approved_plan = create_approved_plan()

    approval = approval_gate.create_approval(
        approved_plan=approved_plan,
        created_by="pytest",
    )

    approval_gate.approve(
        approval_id=approval["approval_id"],
        approved_by="pytest-user",
    )

    return approval["approval_id"], approved_plan


def execute_with_approval(engine, response):

    approval_id, approved_plan = create_approval()

    return engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )


# --------------------------------------------------
# BASIC EXECUTION TESTS
# --------------------------------------------------

def test_create_file(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "export const test = true;",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "success"

    assert (
        engine.project_root / "frontend/test.ts"
    ).read_text() == "export const test = true;"


def test_replace_file_and_create_backup(engine):

    target = engine.project_root / "frontend/test.ts"

    target.write_text("old content")

    response = make_response([
        make_file(
            "frontend/test.ts",
            "replace",
            "new content",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "success"
    assert target.read_text() == "new content"
    assert len(result["backups_created"]) == 1

    backup = (
        engine.project_root /
        result["backups_created"][0]
    )

    assert backup.read_text() == "old content"


def test_reject_existing_file_creation(engine):

    target = engine.project_root / "frontend/test.ts"

    target.write_text("existing content")

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "new content",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"
    assert target.read_text() == "existing content"


def test_reject_replacement_of_missing_file(engine):

    response = make_response([
        make_file(
            "frontend/missing.ts",
            "replace",
            "new content",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/missing.ts"
    ).exists()


# --------------------------------------------------
# PATH VALIDATION TESTS
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "../outside.ts",
        "/tmp/outside.ts",
        "backend/app/main.py",
        "frontend/../backend/main.py",
        "",
        "frontend\\outside.ts",
    ],
)
def test_reject_unsafe_paths(engine, path):

    with pytest.raises(ValueError):
        engine.validate_path(path)


def test_reject_protected_authentication_file(engine):

    with pytest.raises(ValueError):
        engine.validate_path(
            "frontend/src/lib/api.ts"
        )


def test_reject_protected_directory(engine):

    with pytest.raises(ValueError):
        engine.validate_path(
            "frontend/node_modules/test.ts"
        )


def test_reject_duplicate_paths(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "first",
        ),
        make_file(
            "frontend/test.ts",
            "create",
            "second",
        ),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/test.ts"
    ).exists()


def test_reject_entire_batch_when_one_file_is_invalid(engine):

    response = make_response([
        make_file(
            "frontend/valid.ts",
            "create",
            "valid content",
        ),
        make_file(
            "../invalid.ts",
            "create",
            "invalid content",
        ),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/valid.ts"
    ).exists()


def test_reject_env_files(engine):

    for path in [
        "frontend/.env",
        "frontend/.env.local",
        "frontend/src/.env.production",
    ]:
        with pytest.raises(ValueError):
            engine.validate_path(path)


def test_reject_case_insensitive_auth_file(engine):

    with pytest.raises(ValueError):
        engine.validate_path(
            "frontend/src/lib/API.ts"
        )


# --------------------------------------------------
# ROLLBACK TESTS
# --------------------------------------------------

def test_rollback_removes_created_files(engine, monkeypatch):

    original_write = engine.write_file
    call_count = 0

    def failing_write(target, content, action):

        nonlocal call_count
        call_count += 1

        if call_count == 2:
            raise OSError("Simulated disk failure")

        return original_write(target, content, action)

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_write,
    )

    response = make_response([
        make_file("frontend/first.ts", "create", "first"),
        make_file("frontend/second.ts", "create", "second"),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rolled_back"

    assert not (
        engine.project_root / "frontend/first.ts"
    ).exists()

    assert not (
        engine.project_root / "frontend/second.ts"
    ).exists()


def test_rollback_restores_replaced_files(engine, monkeypatch):

    first = engine.project_root / "frontend/first.ts"
    second = engine.project_root / "frontend/second.ts"

    first.write_text("original first")
    second.write_text("original second")

    original_write = engine.write_file
    call_count = 0

    def failing_write(target, content, action):

        nonlocal call_count
        call_count += 1

        if call_count == 2:
            raise OSError("Simulated disk failure")

        return original_write(target, content, action)

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_write,
    )

    response = make_response([
        make_file("frontend/first.ts", "replace", "updated first"),
        make_file("frontend/second.ts", "replace", "updated second"),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rolled_back"

    assert first.read_text() == "original first"
    assert second.read_text() == "original second"


def test_rollback_when_create_fails_after_write(engine, monkeypatch):

    original_write = engine.write_file

    def failing_after_write(target, content, action):

        original_write(target, content, action)

        raise OSError("Simulated failure after file creation")

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_after_write,
    )

    response = make_response([
        make_file(
            "frontend/created.ts",
            "create",
            "new content",
        )
    ])

    result = execute_with_approval(engine, response)

    target = engine.project_root / "frontend/created.ts"

    assert result["status"] == "rolled_back"
    assert not target.exists()


def test_rollback_when_replace_fails_after_write(engine, monkeypatch):

    target = engine.project_root / "frontend/existing.ts"
    target.write_text("original content")

    original_write = engine.write_file

    def failing_after_write(target, content, action):

        original_write(target, content, action)

        raise OSError("Simulated failure after file replacement")

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_after_write,
    )

    response = make_response([
        make_file(
            "frontend/existing.ts",
            "replace",
            "updated content",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rolled_back"
    assert target.read_text() == "original content"


# --------------------------------------------------
# HUMAN APPROVAL TESTS
# --------------------------------------------------

def test_reject_execution_without_valid_approval(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "test content",
        )
    ])

    result = engine.execute(
        generated_response=response,
        approval_id="invalid-approval-id",
        approved_plan=create_approved_plan(),
    )

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/test.ts"
    ).exists()


def test_reject_execution_when_approved_plan_is_modified(engine):

    approval_id, approved_plan = create_approval()

    modified_plan = approved_plan + "\nAdditional unauthorized scope."

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "test content",
        )
    ])

    result = engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=modified_plan,
    )

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/test.ts"
    ).exists()


def test_reject_reusing_consumed_approval(engine):

    approval_id, approved_plan = create_approval()

    first_response = make_response([
        make_file(
            "frontend/first.ts",
            "create",
            "first content",
        )
    ])

    first_result = engine.execute(
        generated_response=first_response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert first_result["status"] == "success"

    second_response = make_response([
        make_file(
            "frontend/second.ts",
            "create",
            "second content",
        )
    ])

    second_result = engine.execute(
        generated_response=second_response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert second_result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/second.ts"
    ).exists()
