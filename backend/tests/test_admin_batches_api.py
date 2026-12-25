
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    User,
)
from app.main import app


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_current_reviewer, None)
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def authorized_client(client, db_session):
    reviewer = User(
        id=uuid.uuid4(),
        email="reviewer@example.com",
        password_hash="test-password-hash",
        role="SUPER_ADMIN",
        is_active=True,
    )
    faculty = User(
        id=uuid.uuid4(),
        email="faculty@example.com",
        password_hash="test-password-hash",
        role="FACULTY",
        is_active=True,
    )

    db_session.add_all([reviewer, faculty])
    db_session.flush()

    course = Course(
        id=uuid.uuid4(),
        created_by=reviewer.id,
        title="RAS Exam",
        description="RAS preparation",
        category="Exams",
        price=0,
        status="PUBLISHED",
    )
    db_session.add(course)
    db_session.flush()

    app.dependency_overrides[get_current_reviewer] = (
        lambda: reviewer
    )

    return client, db_session, reviewer, faculty, course


def create_batch(
    db_session,
    faculty_id,
    course_id,
    status_value=CourseBatchStatus.PENDING,
):
    batch = CourseBatch(
        id=uuid.uuid4(),
        course_id=course_id,
        faculty_id=faculty_id,
        name="RAS 2027 Morning Batch",
        description="Complete RAS preparation batch",
        schedule="Monday to Friday, 8 AM",
        duration="12 months",
        price=5000,
        status=status_value,
    )
    db_session.add(batch)
    db_session.flush()
    return batch


def test_list_pending_batches_returns_only_pending(
    authorized_client,
):
    client, db, _reviewer, faculty, course = authorized_client

    pending = create_batch(db, faculty.id, course.id)
    create_batch(
        db,
        faculty.id,
        course.id,
        CourseBatchStatus.DRAFT,
    )

    response = client.get("/api/admin/batches")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["batch"]["id"] == str(pending.id)
    assert response.json()[0]["course_title"] == "RAS Exam"
    assert response.json()[0]["faculty_email"] == faculty.email


def test_list_pending_batches_requires_reviewer_authentication(
    client,
):
    response = client.get("/api/admin/batches")

    assert response.status_code == 401


def test_get_batch_for_review_success(authorized_client):
    client, db, _reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.get(
        f"/api/admin/batches/{batch.id}"
    )

    assert response.status_code == 200
    assert response.json()["batch"]["id"] == str(batch.id)
    assert response.json()["batch"]["status"] == "PENDING"


def test_get_batch_for_review_returns_404(authorized_client):
    client, *_ = authorized_client

    response = client.get(
        f"/api/admin/batches/{uuid.uuid4()}"
    )

    assert response.status_code == 404


def test_approve_batch_success(authorized_client):
    client, db, reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.post(
        f"/api/admin/batches/{batch.id}/approve",
        json={"comment": "Batch details verified."},
    )

    assert response.status_code == 200

    result = response.json()["batch"]

    assert result["status"] == "APPROVED"
    assert result["reviewed_by"] == str(reviewer.id)
    assert result["reviewed_at"] is not None
    assert result["review_comment"] == "Batch details verified."


def test_approve_batch_without_comment(authorized_client):
    client, db, _reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.post(
        f"/api/admin/batches/{batch.id}/approve",
        json={},
    )

    assert response.status_code == 200
    assert response.json()["batch"]["status"] == "APPROVED"
    assert response.json()["batch"]["review_comment"] is None


def test_reject_batch_success(authorized_client):
    client, db, reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.post(
        f"/api/admin/batches/{batch.id}/reject",
        json={"reason": "Please correct the batch schedule."},
    )

    assert response.status_code == 200

    result = response.json()["batch"]

    assert result["status"] == "REJECTED"
    assert result["reviewed_by"] == str(reviewer.id)
    assert result["reviewed_at"] is not None
    assert result["review_comment"] == (
        "Please correct the batch schedule."
    )


def test_request_batch_changes_success(authorized_client):
    client, db, reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.post(
        f"/api/admin/batches/{batch.id}/request-changes",
        json={"comment": "Please provide a clearer duration."},
    )

    assert response.status_code == 200

    result = response.json()["batch"]

    assert result["status"] == "CHANGES_REQUESTED"
    assert result["reviewed_by"] == str(reviewer.id)
    assert result["reviewed_at"] is not None
    assert result["review_comment"] == (
        "Please provide a clearer duration."
    )


@pytest.mark.parametrize(
    ("action", "payload"),
    [
        ("approve", {}),
        ("reject", {"reason": "Not suitable"}),
        ("request-changes", {"comment": "Please update"}),
    ],
)
def test_review_action_rejects_non_pending_batch(
    authorized_client,
    action,
    payload,
):
    client, db, _reviewer, faculty, course = authorized_client

    batch = create_batch(
        db,
        faculty.id,
        course.id,
        CourseBatchStatus.APPROVED,
    )

    response = client.post(
        f"/api/admin/batches/{batch.id}/{action}",
        json=payload,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Only pending batches can be reviewed"
    )


def test_reviewer_cannot_review_own_batch(
    authorized_client,
):
    client, db, reviewer, _faculty, course = authorized_client

    batch = create_batch(
        db,
        reviewer.id,
        course.id,
    )

    response = client.post(
        f"/api/admin/batches/{batch.id}/approve",
        json={},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Reviewers cannot review their own batches"
    )


@pytest.mark.parametrize(
    ("action", "payload"),
    [
        ("reject", {"reason": "   "}),
        ("request-changes", {"comment": "   "}),
    ],
)
def test_review_actions_reject_blank_comments(
    authorized_client,
    action,
    payload,
):
    client, db, _reviewer, faculty, course = authorized_client
    batch = create_batch(db, faculty.id, course.id)

    response = client.post(
        f"/api/admin/batches/{batch.id}/{action}",
        json=payload,
    )

    assert response.status_code == 409
