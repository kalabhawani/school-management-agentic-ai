import uuid
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.config import (
    DATABASE_HOST,
    DATABASE_PASSWORD,
    DATABASE_PORT,
    DATABASE_USER,
)
from app.core import security, student_security
from app.core.security import hash_password
from app.database.connection import Base, get_db
from app.database.models import Course, Student, User
from app.main import app

TEST_DATABASE_NAME = "school_management_test"
TEST_JWT_SECRET = "test-secret-key-for-unit-tests-32bytes"


@pytest.fixture(scope="session")
def test_engine():
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=DATABASE_USER,
        password=DATABASE_PASSWORD,
        host=DATABASE_HOST,
        port=int(DATABASE_PORT),
        database=TEST_DATABASE_NAME,
    )
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def test_jwt_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )
    monkeypatch.setattr(
        student_security,
        "JWT_SECRET_KEY",
        TEST_JWT_SECRET,
    )


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)


def create_test_student(db, is_active=True):
    student = Student(
        id=uuid.uuid4(),
        full_name="Test Student",
        email=f"{uuid.uuid4()}@example.com",
        password_hash=hash_password("StrongPassword123!"),
        is_active=is_active,
    )
    db.add(student)
    db.flush()
    return student


def create_test_admin(db):
    admin = User(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4()}@example.com",
        password_hash=hash_password("AdminPassword123!"),
        role="SUPER_ADMIN",
        is_active=True,
    )
    db.add(admin)
    db.flush()
    return admin


def create_test_course(db, created_by, status="DRAFT", title="Test Course"):
    course = Course(
        id=uuid.uuid4(),
        created_by=created_by,
        title=title,
        description="Course description for testing",
        category="UPSC Exams",
        price=Decimal("499.00"),
        status=status,
    )
    db.add(course)
    db.flush()
    return course


def student_headers(student):
    token = security.create_access_token(
        user_id=str(student.id),
        role="STUDENT",
    )
    return {"Authorization": f"Bearer {token}"}


def admin_headers(admin):
    token = security.create_access_token(
        user_id=str(admin.id),
        role=admin.role,
    )
    return {"Authorization": f"Bearer {token}"}


def test_student_course_list_returns_only_published_courses(
    client,
    db,
):
    admin = create_test_admin(db)

    published = create_test_course(
        db,
        admin.id,
        status="PUBLISHED",
        title="Published Course",
    )
    create_test_course(
        db,
        admin.id,
        status="DRAFT",
        title="Draft Course",
    )

    student = create_test_student(db)

    response = client.get(
        "/api/student/courses",
        headers=student_headers(student),
    )

    assert response.status_code == 200

    courses = response.json()

    assert len(courses) == 1
    assert courses[0]["id"] == str(published.id)
    assert courses[0]["title"] == "Published Course"
    assert courses[0]["status"] == "PUBLISHED"


def test_student_course_list_requires_authentication(client):
    response = client.get("/api/student/courses")

    assert response.status_code == 401


def test_student_course_list_rejects_admin_token(client, db):
    admin = create_test_admin(db)

    response = client.get(
        "/api/student/courses",
        headers=admin_headers(admin),
    )

    assert response.status_code == 401


def test_student_can_view_published_course_details(client, db):
    admin = create_test_admin(db)
    student = create_test_student(db)

    course = create_test_course(
        db,
        admin.id,
        status="PUBLISHED",
        title="UPSC Foundation",
    )

    response = client.get(
        f"/api/student/courses/{course.id}",
        headers=student_headers(student),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(course.id)
    assert data["title"] == "UPSC Foundation"
    assert data["category"] == "UPSC Exams"
    assert data["price"] == "499.00"
    assert data["status"] == "PUBLISHED"


def test_student_cannot_view_draft_course(client, db):
    admin = create_test_admin(db)
    student = create_test_student(db)

    course = create_test_course(
        db,
        admin.id,
        status="DRAFT",
    )

    response = client.get(
        f"/api/student/courses/{course.id}",
        headers=student_headers(student),
    )

    assert response.status_code == 404


def test_student_course_details_returns_404_for_unknown_course(
    client,
    db,
):
    student = create_test_student(db)

    response = client.get(
        f"/api/student/courses/{uuid.uuid4()}",
        headers=student_headers(student),
    )

    assert response.status_code == 404


def test_student_course_list_rejects_inactive_student(client, db):
    student = create_test_student(
        db,
        is_active=False,
    )

    response = client.get(
        "/api/student/courses",
        headers=student_headers(student),
    )

    assert response.status_code == 401


def test_student_course_list_supports_pagination(client, db):
    admin = create_test_admin(db)
    student = create_test_student(db)

    for index in range(3):
        create_test_course(
            db,
            admin.id,
            status="PUBLISHED",
            title=f"Published Course {index}",
        )

    response = client.get(
        "/api/student/courses?skip=0&limit=2",
        headers=student_headers(student),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2