
import pytest

from pathlib import Path

from app.agents.execution_engine import ExecutionEngine


@pytest.fixture
def engine(tmp_path):

    instance = ExecutionEngine()

    instance.project_root = tmp_path
    instance.backup_root = tmp_path / ".agent_backups"

    (tmp_path / "frontend").mkdir()

    return instance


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


def test_create_file(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "export const test = true;",
        )
    ])

    result = engine.execute(response)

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

    result = engine.execute(response)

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

    result = engine.execute(response)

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

    result = engine.execute(response)

    assert result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/missing.ts"
    ).exists()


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

    result = engine.execute(response)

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

    result = engine.execute(response)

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
        failing_write
    )

    response = make_response([
        make_file("frontend/first.ts", "create", "first"),
        make_file("frontend/second.ts", "create", "second"),
    ])

    result = engine.execute(response)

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
        failing_write
    )

    response = make_response([
        make_file("frontend/first.ts", "replace", "updated first"),
        make_file("frontend/second.ts", "replace", "updated second"),
    ])

    result = engine.execute(response)

    assert result["status"] == "rolled_back"
    assert first.read_text() == "original first"
    assert second.read_text() == "original second"
