import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.database.connection import get_db
from app.database.models import User
from app.main import app


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


def create_user(
    db_session,
    email: str,
    role: str,
) -> User:
    user = User(
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        role=role,
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_faculty(db_session, email="faculty@example.com"):
    return create_user(db_session, email, "FACULTY")


def create_reviewer(db_session, email="reviewer@example.com"):
    return create_user(db_session, email, "ADMIN")


def faculty_login(client, faculty):
    response = client.post(
        "/api/faculty/auth/login",
        json={
            "email": faculty.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}",
    }


def reviewer_login(client, reviewer):
    response = client.post(
        "/api/reviewer/auth/login",
        json={
            "email": reviewer.email,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}",
    }


def create_profile(client, faculty):
    headers = faculty_login(client, faculty)

    response = client.post(
        "/api/faculty/profile",
        headers=headers,
        json={
            "full_name": "Test Faculty",
            "phone": "9876543210",
            "qualification": "M.Sc.",
            "experience": "5 years",
            "specialization": "Mathematics",
            "bio": "Experienced mathematics teacher.",
        },
    )

    assert response.status_code == 201

    return response.json(), headers


def submit_profile(client, faculty):
    _profile, faculty_headers = create_profile(client, faculty)

    response = client.post(
        "/api/faculty/profile/submit",
        headers=faculty_headers,
    )

    assert response.status_code == 200

    return response.json(), faculty_headers


# ---------------------------------------------------------
# Faculty profile tests
# ---------------------------------------------------------


def test_unauthenticated_faculty_cannot_access_profile(client):
    response = client.get("/api/faculty/profile")

    assert response.status_code == 401


def test_faculty_can_create_profile(client, db_session):
    faculty = create_faculty(db_session)
    headers = faculty_login(client, faculty)

    response = client.post(
        "/api/faculty/profile",
        headers=headers,
        json={
            "full_name": "  Test Faculty  ",
            "phone": "9876543210",
            "qualification": "M.Sc.",
            "experience": "5 years",
            "specialization": "Mathematics",
            "bio": "Experienced teacher.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == "Test Faculty"
    assert data["status"] == "DRAFT"
    assert data["user_id"] == str(faculty.id)


def test_faculty_cannot_create_duplicate_profile(client, db_session):
    faculty = create_faculty(db_session)
    headers = faculty_login(client, faculty)

    payload = {"full_name": "Test Faculty"}

    first = client.post(
        "/api/faculty/profile",
        headers=headers,
        json=payload,
    )

    second = client.post(
        "/api/faculty/profile",
        headers=headers,
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["detail"] == "Faculty profile already exists"


def test_faculty_can_get_own_profile(client, db_session):
    faculty = create_faculty(db_session)
    created, headers = create_profile(client, faculty)

    response = client.get(
        "/api/faculty/profile",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["full_name"] == "Test Faculty"


def test_faculty_cannot_get_another_facultys_profile(
    client,
    db_session,
):
    faculty_one = create_faculty(
        db_session,
        "faculty1@example.com",
    )
    faculty_two = create_faculty(
        db_session,
        "faculty2@example.com",
    )

    create_profile(client, faculty_one)

    headers_two = faculty_login(client, faculty_two)

    response = client.get(
        "/api/faculty/profile",
        headers=headers_two,
    )

    assert response.status_code == 404


def test_faculty_can_update_draft_profile(client, db_session):
    faculty = create_faculty(db_session)
    _, headers = create_profile(client, faculty)

    response = client.put(
        "/api/faculty/profile",
        headers=headers,
        json={
            "full_name": "  Updated Faculty  ",
            "qualification": "Ph.D.",
            "experience": "8 years",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["full_name"] == "Updated Faculty"
    assert data["qualification"] == "Ph.D."
    assert data["experience"] == "8 years"
    assert data["status"] == "DRAFT"


def test_faculty_cannot_update_missing_profile(client, db_session):
    faculty = create_faculty(db_session)
    headers = faculty_login(client, faculty)

    response = client.put(
        "/api/faculty/profile",
        headers=headers,
        json={"full_name": "Updated Faculty"},
    )

    assert response.status_code == 404


def test_faculty_can_submit_profile_for_review(client, db_session):
    faculty = create_faculty(db_session)
    _, headers = create_profile(client, faculty)

    response = client.post(
        "/api/faculty/profile/submit",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"


def test_faculty_cannot_submit_missing_profile(client, db_session):
    faculty = create_faculty(db_session)
    headers = faculty_login(client, faculty)

    response = client.post(
        "/api/faculty/profile/submit",
        headers=headers,
    )

    assert response.status_code == 404


def test_faculty_cannot_update_pending_profile(client, db_session):
    faculty = create_faculty(db_session)
    _, headers = submit_profile(client, faculty)

    response = client.put(
        "/api/faculty/profile",
        headers=headers,
        json={"full_name": "Changed Name"},
    )

    assert response.status_code == 400


def test_faculty_cannot_submit_pending_profile_again(
    client,
    db_session,
):
    faculty = create_faculty(db_session)
    _, headers = submit_profile(client, faculty)

    response = client.post(
        "/api/faculty/profile/submit",
        headers=headers,
    )

    assert response.status_code == 400


def test_whitespace_only_name_cannot_be_submitted(
    client,
    db_session,
):
    faculty = create_faculty(db_session)
    headers = faculty_login(client, faculty)

    create_response = client.post(
        "/api/faculty/profile",
        headers=headers,
        json={"full_name": "  "},
    )

    # Current implementation permits this at creation.
    assert create_response.status_code == 201

    submit_response = client.post(
        "/api/faculty/profile/submit",
        headers=headers,
    )

    assert submit_response.status_code == 400
    assert submit_response.json()["detail"] == (
        "Faculty full name is required"
    )


# ---------------------------------------------------------
# Reviewer profile review tests
# ---------------------------------------------------------


def test_unauthenticated_user_cannot_list_pending_profiles(client):
    response = client.get("/api/admin/faculty-profiles")

    assert response.status_code == 401


def test_reviewer_can_list_pending_profiles(client, db_session):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, _ = submit_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.get(
        "/api/admin/faculty-profiles",
        headers=headers,
    )

    assert response.status_code == 200

    profiles = response.json()

    assert len(profiles) == 1
    assert profiles[0]["profile"]["id"] == submitted["id"]
    assert profiles[0]["faculty_email"] == faculty.email


def test_reviewer_can_get_profile_for_review(client, db_session):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, _ = submit_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.get(
        f"/api/admin/faculty-profiles/{submitted['id']}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["profile"]["id"] == submitted["id"]


def test_reviewer_can_approve_profile(client, db_session):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, _ = submit_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.post(
        f"/api/admin/faculty-profiles/{submitted['id']}/approve",
        headers=headers,
        json={"comment": "Profile verified."},
    )

    assert response.status_code == 200

    profile = response.json()["profile"]

    assert profile["status"] == "APPROVED"
    assert profile["review_comment"] == "Profile verified."
    assert profile["reviewed_by"] == str(reviewer.id)
    assert profile["reviewed_at"] is not None


def test_reviewer_can_reject_profile(client, db_session):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, _ = submit_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.post(
        f"/api/admin/faculty-profiles/{submitted['id']}/reject",
        headers=headers,
        json={"reason": "Insufficient qualification details."},
    )

    assert response.status_code == 200

    profile = response.json()["profile"]

    assert profile["status"] == "REJECTED"
    assert profile["rejection_reason"] == (
        "Insufficient qualification details."
    )
    assert profile["reviewed_by"] == str(reviewer.id)
    assert profile["reviewed_at"] is not None


def test_reviewer_can_request_profile_changes(client, db_session):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, _ = submit_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.post(
        f"/api/admin/faculty-profiles/{submitted['id']}/request-changes",
        headers=headers,
        json={"comment": "Please update your qualification."},
    )

    assert response.status_code == 200

    profile = response.json()["profile"]

    assert profile["status"] == "CHANGES_REQUESTED"
    assert profile["review_comment"] == (
        "Please update your qualification."
    )
    assert profile["reviewed_by"] == str(reviewer.id)


def test_faculty_can_update_and_resubmit_after_changes_requested(
    client,
    db_session,
):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    submitted, faculty_headers = submit_profile(client, faculty)

    reviewer_headers = reviewer_login(client, reviewer)

    review_response = client.post(
        f"/api/admin/faculty-profiles/{submitted['id']}/request-changes",
        headers=reviewer_headers,
        json={"comment": "Update your qualification."},
    )

    assert review_response.status_code == 200
    assert review_response.json()["profile"]["status"] == (
        "CHANGES_REQUESTED"
    )

    update_response = client.put(
        "/api/faculty/profile",
        headers=faculty_headers,
        json={"qualification": "Updated qualification"},
    )

    assert update_response.status_code == 200
    assert update_response.json()["status"] == "CHANGES_REQUESTED"

    submit_response = client.post(
        "/api/faculty/profile/submit",
        headers=faculty_headers,
    )

    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "PENDING"
    assert submit_response.json()["reviewed_by"] is None
    assert submit_response.json()["reviewed_at"] is None


def test_reviewer_cannot_review_non_pending_profile(
    client,
    db_session,
):
    faculty = create_faculty(db_session)
    reviewer = create_reviewer(db_session)

    created, _ = create_profile(client, faculty)

    headers = reviewer_login(client, reviewer)

    response = client.post(
        f"/api/admin/faculty-profiles/{created['id']}/approve",
        headers=headers,
        json={"comment": "Approved."},
    )

    assert response.status_code == 409


def test_faculty_token_cannot_access_reviewer_endpoints(
    client,
    db_session,
):
    faculty = create_faculty(db_session)
    faculty_headers = faculty_login(client, faculty)

    response = client.get(
        "/api/admin/faculty-profiles",
        headers=faculty_headers,
    )

    assert response.status_code == 401


def test_reviewer_get_missing_profile_returns_404(
    client,
    db_session,
):
    reviewer = create_reviewer(db_session)
    headers = reviewer_login(client, reviewer)

    response = client.get(
        "/api/admin/faculty-profiles/"
        "00000000-0000-0000-0000-000000000000",
        headers=headers,
    )

    assert response.status_code == 404
