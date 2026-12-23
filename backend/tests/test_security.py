import jwt
import pytest

from app.config import JWT_ALGORITHM
from app.core import security


def test_hash_password_returns_different_hashes():
    password = "StrongPassword@123"

    first_hash = security.hash_password(password)
    second_hash = security.hash_password(password)

    assert first_hash != second_hash


def test_verify_password_with_correct_password():
    password = "StrongPassword@123"

    hashed_password = security.hash_password(password)

    assert security.verify_password(
        password,
        hashed_password,
    ) is True


def test_verify_password_with_incorrect_password():
    hashed_password = security.hash_password(
        "StrongPassword@123"
    )

    assert security.verify_password(
        "WrongPassword@123",
        hashed_password,
    ) is False


def test_create_access_token_contains_expected_claims(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        "test-secret-key-for-unit-tests-32bytes",
    )

    token = security.create_access_token(
        user_id="12345",
        role="SUPER_ADMIN",
    )

    payload = jwt.decode(
        token,
        "test-secret-key-for-unit-tests-32bytes",
        algorithms=[JWT_ALGORITHM],
    )

    assert payload["sub"] == "12345"
    assert payload["role"] == "SUPER_ADMIN"
    assert payload["type"] == "access"
    assert "iat" in payload
    assert "exp" in payload


def test_create_access_token_fails_without_secret(monkeypatch):
    monkeypatch.setattr(
        security,
        "JWT_SECRET_KEY",
        "",
    )

    with pytest.raises(
        RuntimeError,
        match="JWT_SECRET_KEY is not configured",
    ):
        security.create_access_token(
            user_id="12345",
            role="SUPER_ADMIN",
        )


def test_generate_refresh_token_returns_unique_tokens():
    first_token = security.generate_refresh_token()
    second_token = security.generate_refresh_token()

    assert first_token != second_token
    assert len(first_token) > 50


def test_hash_refresh_token_returns_sha256_hash():
    token = "sample-refresh-token"

    hashed_token = security.hash_refresh_token(token)

    assert len(hashed_token) == 64
    assert hashed_token == security.hash_refresh_token(token)
    assert hashed_token != token


def test_refresh_token_hashes_are_different_for_different_tokens():
    first_hash = security.hash_refresh_token("token-one")
    second_hash = security.hash_refresh_token("token-two")

    assert first_hash != second_hash
