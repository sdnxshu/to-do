"""Tests for /auth routes: register, login, /me."""
from tests.conftest import register_and_login


# ── Register ──────────────────────────────────────────────────────────────────

def test_register_success(client):
    res = client.post("/auth/register", json={
        "email": "alice@example.com",
        "username": "alice",
        "password": "password123",
    })
    assert res.status_code == 201
    data = res.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert "password" not in data          # password must never be returned
    assert "hashed_pw" not in data


def test_register_duplicate_email(client):
    payload = {"email": "dup@example.com", "username": "user1", "password": "pass"}
    client.post("/auth/register", json=payload)
    res = client.post("/auth/register", json={**payload, "username": "user2"})
    assert res.status_code == 400
    assert "Email already registered" in res.json()["detail"]


def test_register_duplicate_username(client):
    client.post("/auth/register", json={"email": "a@example.com", "username": "same", "password": "pass"})
    res = client.post("/auth/register", json={"email": "b@example.com", "username": "same", "password": "pass"})
    assert res.status_code == 400
    assert "Username already taken" in res.json()["detail"]


# ── Login ─────────────────────────────────────────────────────────────────────

def test_login_success(client):
    client.post("/auth/register", json={"email": "bob@example.com", "username": "bob", "password": "mypassword"})
    res = client.post("/auth/login", data={"username": "bob", "password": "mypassword"})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post("/auth/register", json={"email": "c@example.com", "username": "carol", "password": "correct"})
    res = client.post("/auth/login", data={"username": "carol", "password": "wrong"})
    assert res.status_code == 401


def test_login_nonexistent_user(client):
    res = client.post("/auth/login", data={"username": "ghost", "password": "pass"})
    assert res.status_code == 401


# ── /me ───────────────────────────────────────────────────────────────────────

def test_get_me(client):
    headers = register_and_login(client, "dave", "pass123")
    res = client.get("/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["username"] == "dave"


def test_get_me_no_token(client):
    res = client.get("/auth/me")
    assert res.status_code == 401


def test_get_me_invalid_token(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer totally.fake.token"})
    assert res.status_code == 401