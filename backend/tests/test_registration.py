from uuid import uuid4

import pytest
from sqlalchemy import select

from app.auth import hasher
from app.db import User


@pytest.fixture
def registration():
    return {"login": f"test_{uuid4().hex[:16]}", "password": "TestPass42!"}


def test_registration_creates_user_with_hash(client_and_db, registration):
    client, db = client_and_db
    response = client.post("/api/register", json=registration)

    assert response.status_code == 201
    assert response.json() == {"message": "Пользователь создан"}
    user = db.scalar(select(User).where(User.login == registration["login"]))
    assert user is not None
    assert user.created_at is not None
    assert user.password_hash.startswith("$argon2id$")
    assert hasher.verify(user.password_hash, registration["password"])


def test_duplicate_login_returns_conflict(client_and_db, registration):
    client, _db = client_and_db
    assert client.post("/api/register", json=registration).status_code == 201

    response = client.post("/api/register", json=registration)

    assert response.status_code == 409
    assert response.json()["detail"] == "Этот логин уже занят"


def test_weak_password_is_rejected(client_and_db, registration):
    client, db = client_and_db
    registration["password"] = "weakpassword"
    response = client.post("/api/register", json=registration)

    assert response.status_code == 422
    assert "спецсимвол" in response.json()["detail"]
    assert registration["password"] not in response.text
    assert db.scalar(select(User).where(User.login == registration["login"])) is None
