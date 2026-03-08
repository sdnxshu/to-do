"""
Unit tests for TodoService.
These tests call the service directly — no HTTP layer involved.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.schemas import TodoCreate, TodoUpdate, UserRegister
from app.services.todo_service import TodoService
from app.services.user_service import UserService

TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture()
def db():
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def owner(db):
    """A persisted user to own todos."""
    return UserService(db).register(
        UserRegister(email="owner@example.com", username="owner", password="pass")
    )


@pytest.fixture()
def other_user(db):
    """A second user — should never be able to touch owner's todos."""
    return UserService(db).register(
        UserRegister(email="other@example.com", username="other", password="pass")
    )


@pytest.fixture()
def service(db):
    return TodoService(db)


@pytest.fixture()
def created_todo(service, owner):
    return service.create(TodoCreate(title="Buy milk", description="2% please"), owner_id=owner.id)


# ── create ────────────────────────────────────────────────────────────────────

def test_create_todo(service, owner):
    todo = service.create(TodoCreate(title="Walk dog"), owner_id=owner.id)
    assert todo.id is not None
    assert todo.title == "Walk dog"
    assert todo.owner_id == owner.id
    assert todo.completed is False


def test_create_todo_default_description(service, owner):
    todo = service.create(TodoCreate(title="No desc"), owner_id=owner.id)
    assert todo.description == ""


# ── get_all ───────────────────────────────────────────────────────────────────

def test_get_all_empty(service, owner):
    assert service.get_all(owner_id=owner.id) == []


def test_get_all_returns_only_owners_todos(service, owner, other_user):
    service.create(TodoCreate(title="Mine"), owner_id=owner.id)
    service.create(TodoCreate(title="Theirs"), owner_id=other_user.id)

    mine = service.get_all(owner_id=owner.id)
    assert len(mine) == 1
    assert mine[0].title == "Mine"


def test_get_all_filter_completed(service, owner):
    t1 = service.create(TodoCreate(title="Done"), owner_id=owner.id)
    service.create(TodoCreate(title="Pending"), owner_id=owner.id)
    service.update(t1.id, owner_id=owner.id, updates=TodoUpdate(completed=True))

    done = service.get_all(owner_id=owner.id, completed=True)
    pending = service.get_all(owner_id=owner.id, completed=False)

    assert len(done) == 1 and done[0].title == "Done"
    assert len(pending) == 1 and pending[0].title == "Pending"


def test_get_all_no_filter_returns_all(service, owner):
    service.create(TodoCreate(title="A"), owner_id=owner.id)
    service.create(TodoCreate(title="B"), owner_id=owner.id)
    assert len(service.get_all(owner_id=owner.id)) == 2


# ── get_one ───────────────────────────────────────────────────────────────────

def test_get_one(service, owner, created_todo):
    todo = service.get_one(created_todo.id, owner_id=owner.id)
    assert todo.title == "Buy milk"


def test_get_one_not_found_raises(service, owner):
    with pytest.raises(ValueError, match="Todo not found"):
        service.get_one(9999, owner_id=owner.id)


def test_get_one_wrong_owner_raises(service, owner, other_user, created_todo):
    """owner's todo is invisible to other_user."""
    with pytest.raises(ValueError, match="Todo not found"):
        service.get_one(created_todo.id, owner_id=other_user.id)


# ── update ────────────────────────────────────────────────────────────────────

def test_update_title(service, owner, created_todo):
    updated = service.update(created_todo.id, owner_id=owner.id, updates=TodoUpdate(title="New title"))
    assert updated.title == "New title"


def test_update_completed(service, owner, created_todo):
    updated = service.update(created_todo.id, owner_id=owner.id, updates=TodoUpdate(completed=True))
    assert updated.completed is True


def test_partial_update_preserves_other_fields(service, owner, created_todo):
    service.update(created_todo.id, owner_id=owner.id, updates=TodoUpdate(completed=True))
    todo = service.get_one(created_todo.id, owner_id=owner.id)
    # description should be untouched
    assert todo.description == "2% please"
    assert todo.title == "Buy milk"


def test_update_not_found_raises(service, owner):
    with pytest.raises(ValueError, match="Todo not found"):
        service.update(9999, owner_id=owner.id, updates=TodoUpdate(title="Ghost"))


def test_update_wrong_owner_raises(service, owner, other_user, created_todo):
    with pytest.raises(ValueError, match="Todo not found"):
        service.update(created_todo.id, owner_id=other_user.id, updates=TodoUpdate(title="Hack"))


# ── delete ────────────────────────────────────────────────────────────────────

def test_delete_todo(service, owner, created_todo):
    service.delete(created_todo.id, owner_id=owner.id)
    with pytest.raises(ValueError, match="Todo not found"):
        service.get_one(created_todo.id, owner_id=owner.id)


def test_delete_not_found_raises(service, owner):
    with pytest.raises(ValueError, match="Todo not found"):
        service.delete(9999, owner_id=owner.id)


def test_delete_wrong_owner_raises(service, owner, other_user, created_todo):
    with pytest.raises(ValueError, match="Todo not found"):
        service.delete(created_todo.id, owner_id=other_user.id)
    # confirm it still exists for the real owner
    assert service.get_one(created_todo.id, owner_id=owner.id) is not None