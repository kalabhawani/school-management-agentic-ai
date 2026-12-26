from datetime import UTC, datetime, timedelta
import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_current_user
from app.database.connection import get_db
from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    FacultyProfile,
    RefreshToken,
    User,
)
from app.database.models.faculty_profile import FacultyProfileStatus
from app.main import app


@pytest.fixture
def admin_client(db_session):
    admin = User(
        id=uuid.uuid4(),
        email="faculty-admin@example.com",
        password_hash="test-password-hash",
        role="SUPER_ADMIN",
        is_active=True,
    )
    db_session.add(admin)
    db_session.flush()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: admin

    with TestClient(app) as client:
        yield client, db_session, admin

    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_db, None)


def _create_faculty(db_session, email="faculty-directory@example.com"):
    faculty = User(
        id=uuid.uuid4(),
        email=email,
        password_hash="test-password-hash",
        role="FACULTY",
        is_active=True,
    )
    db_session.add(faculty)
    db_session.flush()
    return faculty


def test_admin_can_list_faculty_directory(admin_client):
    client, db_session, _ = admin_client
    faculty = _create_faculty(db_session)
    profile = FacultyProfile(
        user_id=faculty.id,
        full_name="Test Faculty",
        status=FacultyProfileStatus.APPROVED,
    )
    db_session.add(profile)
    db_session.flush()

    response = client.get("/api/admin/faculty/directory")

    assert response.status_code == 200
    data = response.json()
    assert data["total_faculty"] == 1
    assert data["approved"] == 1
    assert data["items"][0]["faculty_id"] == str(faculty.id)
    assert data["items"][0]["faculty_email"] == faculty.email
    assert data["items"][0]["profile"]["full_name"] == "Test Faculty"


def test_admin_can_view_courses_created_by_faculty(admin_client):
    client, db_session, admin = admin_client
    faculty = _create_faculty(db_session)

    exam = Course(
        created_by=admin.id,
        title="RAS Exam",
        description="Rajasthan Administrative Services",
        category="RAS",
        status="PUBLISHED",
    )
    db_session.add(exam)
    db_session.flush()

    faculty_course = CourseBatch(
        course_id=exam.id,
        faculty_id=faculty.id,
        name="RAS Prelims",
        description="Preliminary preparation",
        schedule="Weekdays",
        duration="6 months",
        price=0,
        status=CourseBatchStatus.APPROVED,
    )
    db_session.add(faculty_course)
    db_session.flush()

    response = client.get(
        f"/api/admin/faculty/{faculty.id}/courses"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == str(faculty_course.id)
    assert data[0]["exam_title"] == "RAS Exam"
    assert data[0]["name"] == "RAS Prelims"
    assert data[0]["status"] == "APPROVED"
    assert data[0]["materials_count"] == 0


def test_admin_deactivation_preserves_faculty_and_revokes_refresh_tokens(
    admin_client,
):
    client, db_session, _ = admin_client
    faculty = _create_faculty(db_session, "deactivate-faculty@example.com")
    refresh_record = RefreshToken(
        user_id=faculty.id,
        token_hash="a" * 64,
        family_id=uuid.uuid4(),
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    db_session.add(refresh_record)
    db_session.flush()

    response = client.delete(f"/api/admin/faculty/{faculty.id}")

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    db_session.refresh(faculty)
    db_session.refresh(refresh_record)
    assert faculty.is_active is False
    assert refresh_record.revoked_at is not None


def test_admin_deactivation_rejects_unknown_faculty(admin_client):
    client, _, _ = admin_client

    response = client.delete(f"/api/admin/faculty/{uuid.uuid4()}")

    assert response.status_code == 404
