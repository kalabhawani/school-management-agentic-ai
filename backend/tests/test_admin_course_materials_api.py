import uuid

import pytest
from fastapi.testclient import TestClient

from app.api import admin_course_materials
from app.core.reviewer_security import get_current_reviewer
from app.database.connection import get_db
from app.database.models import (
    Course,
    CourseBatch,
    CourseBatchStatus,
    CourseMaterial,
    CourseMaterialStatus,
    User,
)
from app.main import app


@pytest.fixture
def client(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(admin_course_materials, "COURSE_MATERIAL_STORAGE_DIR", tmp_path)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_current_reviewer, None)
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def authorized_client(client, db_session):
    reviewer = User(
        id=uuid.uuid4(),
        email="reviewer-materials@example.com",
        password_hash="test-password-hash",
        role="SUPER_ADMIN",
        is_active=True,
    )
    faculty = User(
        id=uuid.uuid4(),
        email="faculty-materials@example.com",
        password_hash="test-password-hash",
        role="FACULTY",
        is_active=True,
    )
    db_session.add_all([reviewer, faculty])
    db_session.flush()

    exam = Course(
        id=uuid.uuid4(),
        created_by=reviewer.id,
        title="RAS Exam",
        description="RAS preparation",
        category="Exams",
        price=0,
        status="PUBLISHED",
    )
    db_session.add(exam)
    db_session.flush()

    batch = CourseBatch(
        id=uuid.uuid4(),
        course_id=exam.id,
        faculty_id=faculty.id,
        name="RAS Foundation",
        description="Course description",
        schedule="Flexible",
        duration="6 months",
        price=0,
        status=CourseBatchStatus.DRAFT,
    )
    db_session.add(batch)
    db_session.flush()

    app.dependency_overrides[get_current_reviewer] = lambda: reviewer
    return client, db_session, reviewer, faculty, batch


def create_material(db, faculty, batch, storage_key="course/lesson.pdf"):
    material = CourseMaterial(
        id=uuid.uuid4(),
        course_id=batch.course_id,
        batch_id=batch.id,
        faculty_id=faculty.id,
        title="Lesson one",
        description=None,
        original_filename="lesson.pdf",
        storage_key=storage_key,
        content_type="application/pdf",
        file_size=16,
        status=CourseMaterialStatus.PENDING,
    )
    db.add(material)
    db.flush()
    return material


def test_reviewer_can_delete_material_and_storage_file(
    authorized_client, tmp_path
):
    client, db, _reviewer, faculty, batch = authorized_client
    material = create_material(db, faculty, batch)
    stored_path = tmp_path / material.storage_key
    stored_path.parent.mkdir(parents=True)
    stored_path.write_bytes(b"%PDF-1.7\nlesson")

    response = client.delete(f"/api/admin/course-materials/{material.id}")

    assert response.status_code == 204
    assert not stored_path.exists()
    assert db.query(CourseMaterial).filter(CourseMaterial.id == material.id).first() is None


def test_delete_material_requires_reviewer_authentication(client):
    response = client.delete(f"/api/admin/course-materials/{uuid.uuid4()}")
    assert response.status_code == 401


def test_delete_material_returns_404_for_unknown_id(authorized_client):
    client, *_ = authorized_client
    response = client.delete(f"/api/admin/course-materials/{uuid.uuid4()}")
    assert response.status_code == 404


def test_delete_material_rejects_path_outside_storage_root(
    authorized_client, tmp_path
):
    client, db, _reviewer, faculty, batch = authorized_client
    material = create_material(db, faculty, batch, "../outside.pdf")

    response = client.delete(f"/api/admin/course-materials/{material.id}")

    assert response.status_code == 400
    assert db.query(CourseMaterial).filter(CourseMaterial.id == material.id).first() is not None
