
import pytest

from app.agents.execution_engine import ExecutionEngine
from app.agents.approval_gate import approval_gate
from app.agents.coding_agent import AUTHORIZATION_VERSION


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


@pytest.fixture(autouse=True)
def isolate_approval_state(tmp_path, monkeypatch):

    """
    Isolate ApprovalGate state for every test.

    Prevents approvals from leaking between tests
    or consuming approvals from previous test runs.
    """

    state_directory = tmp_path / ".agent_state"

    state_directory.mkdir()

    monkeypatch.setattr(
        approval_gate,
        "project_root",
        tmp_path,
    )

    monkeypatch.setattr(
        approval_gate,
        "state_directory",
        state_directory,
    )

    monkeypatch.setattr(
        approval_gate,
        "database_path",
        state_directory / "approvals.db",
        raising=False,
    )


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

def make_response(files):

    implementation_payload = {
        "authorization_version": AUTHORIZATION_VERSION,
        "task": "Execution engine test task",
        "product_requirements": "Execution engine test requirements",
        "frontend_plan": "Frontend test implementation",
        "backend_plan": "No backend changes required",
        "approved_files": [
            {
                "path": file["path"],
                "action": file["action"],
            }
            for file in files
        ],
    }

    return {
        "summary": "Execution engine test",
        "files": files,
        "test_plan": ["Verify generated files"],
        "assumptions": [],
        "authorization_version": AUTHORIZATION_VERSION,
        "implementation_payload": implementation_payload,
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


def create_approval(
    approved_plan=None,
    implementation_payload=None,
):

    if approved_plan is None:
        approved_plan = create_approved_plan()

    approval = approval_gate.create_approval(
        approved_plan=approved_plan,
        created_by="pytest",
        implementation_payload=implementation_payload,
    )

    approval_gate.approve(
        approval_id=approval["approval_id"],
        approved_by="pytest-user",
    )

    return approval["approval_id"], approved_plan


def execute_with_approval(engine, response):

    approval_id, approved_plan = create_approval(
        implementation_payload=response["implementation_payload"],
    )

    response.setdefault("approval_id", approval_id)
    response.setdefault("approval_verified", True)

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

    assert "frontend/test.ts" in result["files_created"]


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

    assert backup.exists()

    assert backup.read_text() == "old content"

    assert "frontend/test.ts" in result["files_replaced"]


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


def test_reject_protected_auth_service_file(engine):

    with pytest.raises(ValueError):

        engine.validate_path(
            "frontend/src/services/auth.service.ts"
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


def test_reject_case_insensitive_duplicate_paths(engine):

    response = make_response([
        make_file(
            "frontend/Test.ts",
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


def test_reject_sensitive_file_extensions(engine):

    for path in [
        "frontend/private.pem",
        "frontend/private.key",
        "frontend/certificate.p12",
    ]:

        with pytest.raises(ValueError):

            engine.validate_path(path)


def test_reject_empty_batch(engine):

    response = make_response([])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


def test_reject_unsupported_action(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "delete",
            "",
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


def test_reject_oversized_file(engine):

    engine.max_file_size = 10

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "x" * 11,
        )
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


def test_reject_oversized_batch(engine):

    engine.max_file_size = 1024 * 1024
    engine.max_batch_size = 10

    response = make_response([
        make_file(
            "frontend/first.ts",
            "create",
            "x" * 6,
        ),
        make_file(
            "frontend/second.ts",
            "create",
            "y" * 6,
        ),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


# --------------------------------------------------
# RESPONSE VALIDATION TESTS
# --------------------------------------------------

def test_reject_non_dictionary_response(engine):

    approval_id, approved_plan = create_approval()

    result = engine.execute(
        generated_response=[],
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert result["status"] == "rejected"


def test_reject_unexpected_response_fields(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    response["unauthorized_command"] = "rm -rf"

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


def test_reject_mismatched_response_approval_id(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    response["approval_id"] = "different-approval"

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


def test_reject_false_approval_verification(engine):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    response["approval_verified"] = False

    result = execute_with_approval(engine, response)

    assert result["status"] == "rejected"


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

        return original_write(
            target,
            content,
            action,
        )

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_write,
    )

    response = make_response([
        make_file(
            "frontend/first.ts",
            "create",
            "first",
        ),
        make_file(
            "frontend/second.ts",
            "create",
            "second",
        ),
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

        return original_write(
            target,
            content,
            action,
        )

    monkeypatch.setattr(
        engine,
        "write_file",
        failing_write,
    )

    response = make_response([
        make_file(
            "frontend/first.ts",
            "replace",
            "updated first",
        ),
        make_file(
            "frontend/second.ts",
            "replace",
            "updated second",
        ),
    ])

    result = execute_with_approval(engine, response)

    assert result["status"] == "rolled_back"

    assert first.read_text() == "original first"

    assert second.read_text() == "original second"


def test_rollback_when_create_fails_after_write(engine, monkeypatch):

    original_write = engine.write_file

    def failing_after_write(target, content, action):

        original_write(
            target,
            content,
            action,
        )

        raise OSError(
            "Simulated failure after file creation"
        )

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

        original_write(
            target,
            content,
            action,
        )

        raise OSError(
            "Simulated failure after file replacement"
        )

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
# BACKUP INTEGRITY TESTS
# --------------------------------------------------

def test_backup_hash_matches_original(engine):

    target = engine.project_root / "frontend/test.ts"

    target.write_text("original content")

    backup = engine.create_backup(target)

    assert backup.exists()

    assert engine.file_hash(backup) == engine.file_hash(target)

    assert backup in engine._backup_hashes


def test_reject_backup_outside_project_root(engine):

    engine.backup_root = engine.project_root.parent / "outside"

    with pytest.raises(ValueError):

        engine.validate_backup_root()


def test_reject_symlink_backup_root(engine, tmp_path):

    external = tmp_path / "external"

    external.mkdir()

    backup = engine.project_root / ".agent_backups"

    backup.symlink_to(external)

    with pytest.raises(ValueError):

        engine.validate_backup_root()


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

    modified_plan = (
        approved_plan +
        "\nAdditional unauthorized scope."
    )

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

    response = make_response([
        make_file(
            "frontend/first.ts",
            "create",
            "first content",
        )
    ])

    approval_id, approved_plan = create_approval(
        implementation_payload=response["implementation_payload"],
    )

    response["approval_id"] = approval_id
    response["approval_verified"] = True

    first_result = engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert first_result["status"] == "success"

    assert (
        engine.project_root / "frontend/first.ts"
    ).exists()

    # Reuse exactly the same approved request.
    second_result = engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert second_result["status"] == "rejected"


def test_approval_is_consumed_even_after_execution_failure(
    engine,
    monkeypatch,
):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    approval_id, approved_plan = create_approval(
        implementation_payload=response["implementation_payload"],
    )

    response["approval_id"] = approval_id
    response["approval_verified"] = True

    def failing_write(target, content, action):

        raise OSError("Simulated execution failure")

    with monkeypatch.context() as patch:

        patch.setattr(
            engine,
            "write_file",
            failing_write,
        )

        first_result = engine.execute(
            generated_response=response,
            approval_id=approval_id,
            approved_plan=approved_plan,
        )

    assert first_result["status"] == "rolled_back"

    assert not (
        engine.project_root / "frontend/test.ts"
    ).exists()

    # Approval must remain consumed after execution failure.
    second_result = engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert second_result["status"] == "rejected"

    assert not (
        engine.project_root / "frontend/test.ts"
    ).exists()



# --------------------------------------------------
# EXECUTION LOCK TEST
# --------------------------------------------------

def test_reject_concurrent_execution(engine):

    acquired = engine.execution_lock.acquire(
        blocking=False
    )

    assert acquired

    try:

        response = make_response([
            make_file(
                "frontend/test.ts",
                "create",
                "content",
            )
        ])

        approval_id, approved_plan = create_approval()

        result = engine.execute(
            generated_response=response,
            approval_id=approval_id,
            approved_plan=approved_plan,
        )

        assert result["status"] == "rejected"

        assert not (
            engine.project_root / "frontend/test.ts"
        ).exists()

    finally:

        engine.execution_lock.release()

def test_reject_symlink_target(engine, tmp_path):

    external = tmp_path / "external.ts"
    external.write_text("external content")

    target = engine.project_root / "frontend/test.ts"

    target.symlink_to(external)

    with pytest.raises(ValueError):
        engine.validate_path("frontend/test.ts")

def test_reject_symlink_parent_directory(engine, tmp_path):

    external = tmp_path / "external"
    external.mkdir()

    link = engine.project_root / "frontend/external"

    link.symlink_to(external)

    with pytest.raises(ValueError):
        engine.validate_path(
            "frontend/external/test.ts"
        )

def test_reject_non_string_response_keys(engine):

    approval_id, approved_plan = create_approval()

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    response[123] = "invalid"

    result = engine.execute(
        generated_response=response,
        approval_id=approval_id,
        approved_plan=approved_plan,
    )

    assert result["status"] == "rejected"

@pytest.mark.parametrize(
    "verification",
    [
        False,
        None,
        0,
        1,
        "true",
        "yes",
        [],
        {},
    ],
)
def test_reject_invalid_approval_verification(
    engine,
    verification,
):

    response = make_response([
        make_file(
            "frontend/test.ts",
            "create",
            "content",
        )
    ])

    response["approval_verified"] = verification

    result = execute_with_approval(
        engine,
        response,
    )

    assert result["status"] == "rejected"


def test_cleanup_backups_removes_created_backup(engine):

    target = engine.project_root / "frontend/test.ts"
    target.write_text("original content")

    backup = engine.create_backup(target)

    assert backup.exists()

    engine.cleanup_backups({
        target: backup,
    })

    assert not backup.exists()