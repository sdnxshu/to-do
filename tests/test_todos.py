"""Tests for /todos routes — all require authentication."""
from tests.conftest import register_and_login


# ── Create ────────────────────────────────────────────────────────────────────

def test_create_todo(client):
    headers = register_and_login(client)
    res = client.post("/todos", json={"title": "Buy milk", "description": "2% please"}, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Buy milk"
    assert data["description"] == "2% please"
    assert data["completed"] is False


def test_create_todo_requires_auth(client):
    res = client.post("/todos", json={"title": "No auth"})
    assert res.status_code == 401


def test_create_todo_minimal(client):
    """Title is the only required field."""
    headers = register_and_login(client)
    res = client.post("/todos", json={"title": "Just a title"}, headers=headers)
    assert res.status_code == 201
    assert res.json()["description"] == ""


# ── Read ──────────────────────────────────────────────────────────────────────

def test_get_todos_empty(client):
    headers = register_and_login(client)
    res = client.get("/todos", headers=headers)
    assert res.status_code == 200
    assert res.json() == []


def test_get_todos_returns_own_only(client):
    """User A should not see User B's todos."""
    headers_a = register_and_login(client, "userA", "passA")
    headers_b = register_and_login(client, "userB", "passB")

    client.post("/todos", json={"title": "A's todo"}, headers=headers_a)
    client.post("/todos", json={"title": "B's todo"}, headers=headers_b)

    todos_a = client.get("/todos", headers=headers_a).json()
    todos_b = client.get("/todos", headers=headers_b).json()

    assert len(todos_a) == 1 and todos_a[0]["title"] == "A's todo"
    assert len(todos_b) == 1 and todos_b[0]["title"] == "B's todo"


def test_get_todos_filter_completed(client):
    headers = register_and_login(client)
    client.post("/todos", json={"title": "Done"}, headers=headers)
    client.post("/todos", json={"title": "Not done"}, headers=headers)

    # mark first todo as complete
    todo_id = client.get("/todos", headers=headers).json()[0]["id"]
    client.patch(f"/todos/{todo_id}", json={"completed": True}, headers=headers)

    done = client.get("/todos?completed=true", headers=headers).json()
    pending = client.get("/todos?completed=false", headers=headers).json()

    assert all(t["completed"] for t in done)
    assert all(not t["completed"] for t in pending)


def test_get_single_todo(client):
    headers = register_and_login(client)
    created = client.post("/todos", json={"title": "Find me"}, headers=headers).json()
    res = client.get(f"/todos/{created['id']}", headers=headers)
    assert res.status_code == 200
    assert res.json()["title"] == "Find me"


def test_get_todo_not_found(client):
    headers = register_and_login(client)
    res = client.get("/todos/9999", headers=headers)
    assert res.status_code == 404


def test_cannot_get_other_users_todo(client):
    headers_a = register_and_login(client, "ownerA", "passA")
    headers_b = register_and_login(client, "ownerB", "passB")
    todo = client.post("/todos", json={"title": "Private"}, headers=headers_a).json()
    res = client.get(f"/todos/{todo['id']}", headers=headers_b)
    assert res.status_code == 404


# ── Update ────────────────────────────────────────────────────────────────────

def test_update_todo_title(client):
    headers = register_and_login(client)
    todo = client.post("/todos", json={"title": "Old title"}, headers=headers).json()
    res = client.patch(f"/todos/{todo['id']}", json={"title": "New title"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["title"] == "New title"


def test_mark_todo_completed(client):
    headers = register_and_login(client)
    todo = client.post("/todos", json={"title": "Finish me"}, headers=headers).json()
    res = client.patch(f"/todos/{todo['id']}", json={"completed": True}, headers=headers)
    assert res.json()["completed"] is True


def test_partial_update_does_not_reset_fields(client):
    """PATCH should only touch fields that are sent."""
    headers = register_and_login(client)
    todo = client.post("/todos", json={"title": "Keep me", "description": "Don't erase"}, headers=headers).json()
    client.patch(f"/todos/{todo['id']}", json={"completed": True}, headers=headers)
    fetched = client.get(f"/todos/{todo['id']}", headers=headers).json()
    assert fetched["description"] == "Don't erase"
    assert fetched["completed"] is True


def test_update_todo_not_found(client):
    headers = register_and_login(client)
    res = client.patch("/todos/9999", json={"title": "Ghost"}, headers=headers)
    assert res.status_code == 404


# ── Delete ────────────────────────────────────────────────────────────────────

def test_delete_todo(client):
    headers = register_and_login(client)
    todo = client.post("/todos", json={"title": "Delete me"}, headers=headers).json()
    res = client.delete(f"/todos/{todo['id']}", headers=headers)
    assert res.status_code == 200
    # confirm it's gone
    assert client.get(f"/todos/{todo['id']}", headers=headers).status_code == 404


def test_delete_todo_not_found(client):
    headers = register_and_login(client)
    res = client.delete("/todos/9999", headers=headers)
    assert res.status_code == 404


def test_cannot_delete_other_users_todo(client):
    headers_a = register_and_login(client, "delA", "passA")
    headers_b = register_and_login(client, "delB", "passB")
    todo = client.post("/todos", json={"title": "Mine"}, headers=headers_a).json()
    res = client.delete(f"/todos/{todo['id']}", headers=headers_b)
    assert res.status_code == 404
    # still exists for owner
    assert client.get(f"/todos/{todo['id']}", headers=headers_a).status_code == 200