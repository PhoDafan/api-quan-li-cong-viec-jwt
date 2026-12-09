from datetime import datetime, timezone
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.models import User
from app.security import create_access_token


def _email() -> str:
    return f"user-{uuid4().hex}@example.com"


def test_register_stores_hash_not_password(client: TestClient, db_session):
    email = _email()
    password = "matkhau123"
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == email
    assert "password" not in body
    assert "hashed_password" not in body

    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    assert user.hashed_password != password
    assert user.hashed_password.startswith("$argon2")


def test_register_rejects_invalid_email_and_short_password(client: TestClient):
    invalid_email = client.post(
        "/auth/register",
        json={"email": "khong-phai-email", "password": "matkhau123"},
    )
    short_password = client.post(
        "/auth/register",
        json={"email": _email(), "password": "1234567"},
    )
    assert invalid_email.status_code == 422
    assert short_password.status_code == 422


def test_register_duplicate_email_returns_409(client: TestClient):
    email = _email()
    payload = {"email": email, "password": "matkhau123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    duplicate = client.post("/auth/register", json=payload)
    assert duplicate.status_code == 409


def test_login_returns_token_valid_for_configured_minutes(client: TestClient):
    email = _email()
    password = "matkhau123"
    assert (
        client.post(
            "/auth/register",
            json={"email": email, "password": password},
        ).status_code
        == 201
    )
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"

    payload = jwt.decode(
        token, settings.secret_key, algorithms=[settings.algorithm]
    )
    remaining = payload["exp"] - datetime.now(timezone.utc).timestamp()
    expected = settings.access_token_expire_minutes * 60
    assert expected - 10 <= remaining <= expected


def test_login_failure_message_does_not_reveal_whether_email_exists(
    client: TestClient,
):
    email = _email()
    client.post(
        "/auth/register",
        json={"email": email, "password": "matkhau123"},
    )
    unknown = client.post(
        "/auth/login",
        json={"email": _email(), "password": "matkhau123"},
    )
    wrong_password = client.post(
        "/auth/login",
        json={"email": email, "password": "saipassword"},
    )
    assert unknown.status_code == 401
    assert wrong_password.status_code == 401
    assert unknown.json() == wrong_password.json()
    assert unknown.json()["detail"] == "Email hoặc mật khẩu không đúng"


def test_me_requires_valid_token(client: TestClient):
    email = _email()
    password = "matkhau123"
    created = client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    user_id = created.json()["id"]
    login = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    token = login.json()["access_token"]

    missing = client.get("/auth/me")
    invalid = client.get("/auth/me", headers={"Authorization": "Bearer khong-hop-le"})
    expired_token = create_access_token(str(user_id), expires_minutes=-1)
    expired = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    current = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert expired.status_code == 401
    assert current.status_code == 200
    assert current.json()["email"] == email
    assert "hashed_password" not in current.json()
