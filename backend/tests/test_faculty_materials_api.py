
import uuid

import pytest
from fastapi.testclient import TestClient

from app.api import faculty_materials
from app.core import faculty_security, security
from app.core.reviewer_security import get_current_reviewer
from app.core.security import hash_password
from app.database.connection import get_db
from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    CourseMaterial,
    FacultyProfile,
    User,
)
from app.database.models.faculty_profile import FacultyProfileStatus
from app.main import app
from app.services import faculty_material_service
from app.services import storage_service

TEST_JWT_SECRET = "test-secret-key-for-unit-tests-32bytes"


@pytest.fixture(autouse=True)
def test_jwt_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )
    monkeypatch.setattr(
        faculty_security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )


@pytest.fixture
def client(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(
        faculty_material_service,
        "COURSE_MATERIAL_STORAGE_DIR",
        tmp_path,
    )

    monkeypatch.setattr(
        storage_service,
        "STORAGE_PROVIDER",
        "local",
    )

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


def create_user(db, email, role="FACULTY"):
    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def create_faculty(db, email="faculty@example.com", approved=True):
    faculty = create_user(db, email)

    profile = FacultyProfile(
        user_id=faculty.id,
        full_name="Test Faculty",
        status=(
            FacultyProfileStatus.APPROVED
            if approved
            else FacultyProfileStatus.DRAFT
        ),
    )
    db.add(profile)
    db.flush()

    return faculty


def create_batch(db, faculty):
    admin = create_user(
        db,
        f"admin-{uuid.uuid4()}@example.com",
        "SUPER_ADMIN",
    )

    course = Course(
        created_by=admin.id,
        title="Test Course",
        description="Course description",
        category="UPSC Exams",
        price=0,
        status="PUBLISHED",
    )
    db.add(course)
    db.flush()

    batch = CourseBatch(
        course_id=course.id,
        faculty_id=faculty.id,
        name="Test Batch",
        description="Batch description",
        schedule="Monday to Friday",
        duration="3 months",
        price=499,
        status=CourseBatchStatus.DRAFT,
    )
    db.add(batch)
    db.flush()

    return batch


def faculty_headers(client, faculty):
    response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": faculty.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            f"Bearer {response.json()['access_token']}"
        )
    }


def test_faculty_can_upload_pdf(client, db_session, tmp_path):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        data={
            "title": "Chapter One",
            "description": "Introduction PDF",
        },
        files={
            "file": (
                "chapter-one.pdf",
                b"%PDF-1.7\nTest PDF content",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["batch_id"] == str(batch.id)
    assert data["course_id"] == str(batch.course_id)
    assert data["faculty_id"] == str(faculty.id)
    assert data["title"] == "Chapter One"
    assert data["content_type"] == "application/pdf"
    assert data["status"] == "PENDING"
    assert "storage_key" not in data

    stored_files = list(tmp_path.rglob("*.pdf"))
    assert len(stored_files) == 1
    assert stored_files[0].read_bytes() == (
        b"%PDF-1.7\nTest PDF content"
    )


def test_faculty_can_upload_mp4(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    video_content = b"\x00\x00\x00\x18ftypisom"

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "lesson.mp4",
                video_content,
                "video/mp4",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["content_type"] == "video/mp4"
    assert response.json()["status"] == "PENDING"


def test_faculty_can_list_own_batch_materials(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "lesson.pdf",
                b"%PDF-1.7\nLesson",
                "application/pdf",
            )
        },
    )

    response = client.get(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "PENDING"


def test_faculty_cannot_upload_to_another_facultys_batch(
    client,
    db_session,
):
    owner = create_faculty(db_session, "owner@example.com")
    other_faculty = create_faculty(
        db_session,
        "other@example.com",
    )
    batch = create_batch(db_session, owner)
    headers = faculty_headers(client, other_faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "lesson.pdf",
                b"%PDF-1.7\nLesson",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 404


def test_unapproved_faculty_cannot_upload(client, db_session):
    faculty = create_faculty(
        db_session,
        approved=False,
    )
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "lesson.pdf",
                b"%PDF-1.7\nLesson",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 403


def test_upload_requires_authentication(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        files={
            "file": (
                "lesson.pdf",
                b"%PDF-1.7\nLesson",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 401


def test_upload_rejects_unsupported_extension(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "lesson.exe",
                b"MZ executable content",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 415


def test_upload_rejects_invalid_pdf_signature(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "fake.pdf",
                b"This is not a PDF",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 415


def test_upload_rejects_invalid_mp4_signature(client, db_session):
    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "fake.mp4",
                b"This is not an MP4",
                "video/mp4",
            )
        },
    )

    assert response.status_code == 415


def test_upload_rejects_oversized_file(
    client,
    db_session,
    monkeypatch,
):
    

    faculty = create_faculty(db_session)
    batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    monkeypatch.setattr(
        faculty_materials,
        "COURSE_MATERIAL_MAX_FILE_SIZE",
        10,
    )

    response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "large.pdf",
                b"%PDF-1.7\nThis file is too large",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 413


def test_faculty_cannot_list_another_facultys_batch(
    client,
    db_session,
):
    owner = create_faculty(db_session, "owner@example.com")
    other_faculty = create_faculty(
        db_session,
        "other@example.com",
    )
    batch = create_batch(db_session, owner)
    headers = faculty_headers(client, other_faculty)

    response = client.get(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
    )

    assert response.status_code == 404


def test_pdf_limit_is_shared_across_facultys_courses(client, db_session):
    faculty = create_faculty(db_session)
    first_batch = create_batch(db_session, faculty)
    second_batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)

    for index in range(5):
        batch = first_batch if index % 2 == 0 else second_batch
        response = client.post(
            f"/api/faculty/batches/{batch.id}/materials",
            headers=headers,
            files={"file": (f"lesson-{index}.pdf", b"%PDF-1.7\nLesson", "application/pdf")},
        )
        assert response.status_code == 201

    response = client.post(
        f"/api/faculty/batches/{second_batch.id}/materials",
        headers=headers,
        files={"file": ("sixth.pdf", b"%PDF-1.7\nLesson", "application/pdf")},
    )
    assert response.status_code == 400
    assert "at most 5 PDF documents" in response.json()["detail"]


def test_video_limit_is_shared_across_facultys_courses(client, db_session):
    faculty = create_faculty(db_session)
    first_batch = create_batch(db_session, faculty)
    second_batch = create_batch(db_session, faculty)
    headers = faculty_headers(client, faculty)
    video = b"\x00\x00\x00\x18ftypisom"

    for index in range(5):
        batch = first_batch if index % 2 == 0 else second_batch
        response = client.post(
            f"/api/faculty/batches/{batch.id}/materials",
            headers=headers,
            files={"file": (f"lesson-{index}.mp4", video, "video/mp4")},
        )
        assert response.status_code == 201

    response = client.post(
        f"/api/faculty/batches/{second_batch.id}/materials",
        headers=headers,
        files={"file": ("sixth.mp4", video, "video/mp4")},
    )
    assert response.status_code == 400
    assert "at most 5 MP4 videos" in response.json()["detail"]



def test_reviewer_can_delete_material_and_stored_file(
    client,
    db_session,
    tmp_path,
    monkeypatch,
):
    from app.api import admin_course_materials

    reviewer = create_user(
        db_session,
        "storage-reviewer@example.com",
        "SUPER_ADMIN",
    )
    faculty = create_faculty(db_session, "storage-faculty@example.com")
    batch = create_batch(db_session, faculty)
    storage_key = f"{batch.id}/lesson.pdf"
    file_path = tmp_path / storage_key
    file_path.parent.mkdir(parents=True)
    file_path.write_bytes(b"%PDF-1.7\nLesson")

    material = CourseMaterial(
        course_id=batch.course_id,
        batch_id=batch.id,
        faculty_id=faculty.id,
        title="Lesson",
        original_filename="lesson.pdf",
        storage_key=storage_key,
        content_type="application/pdf",
        file_size=file_path.stat().st_size,
    )
    db_session.add(material)
    db_session.flush()
    material_id = material.id

    monkeypatch.setattr(
        admin_course_materials,
        "COURSE_MATERIAL_STORAGE_DIR",
        tmp_path,
    )
    app.dependency_overrides[get_current_reviewer] = lambda: reviewer
    try:
        response = client.delete(
            f"/api/admin/course-materials/{material_id}"
        )
    finally:
        app.dependency_overrides.pop(get_current_reviewer, None)

    assert response.status_code == 204
    assert not file_path.exists()
    assert db_session.query(CourseMaterial).filter(
        CourseMaterial.id == material_id
    ).first() is None

    # Removing the stored row frees a faculty upload slot.
    headers = faculty_headers(client, faculty)
    upload_response = client.post(
        f"/api/faculty/batches/{batch.id}/materials",
        headers=headers,
        files={
            "file": (
                "replacement.pdf",
                b"%PDF-1.7\\nReplacement",
                "application/pdf",
            )
        },
    )
    assert upload_response.status_code == 201
