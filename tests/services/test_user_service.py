"""
Unit tests for UserService.
These tests call the service directly — no HTTP layer involved.
They use the same in-memory DB fixture from conftest.py.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.schemas import UserRegister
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
def service(db):
    return UserService(db)


@pytest.fixture()
def sample_user_data():
    return UserRegister(email="alice@example.com", username="alice", password="secret123")


# ── register ──────────────────────────────────────────────────────────────────

def test_register_creates_user(service, sample_user_data):
    user = service.register(sample_user_data)
    assert user.id is not None
    assert user.username == "alice"
    assert user.email == "alice@example.com"


def test_register_hashes_password(service, sample_user_data):
    user = service.register(sample_user_data)
    assert user.hashed_pw != "secret123"
    assert len(user.hashed_pw) > 20


def test_register_duplicate_email_raises(service, sample_user_data):
    service.register(sample_user_data)
    with pytest.raises(ValueError, match="Email already registered"):
        service.register(UserRegister(email="alice@example.com", username="other", password="pass"))


def test_register_duplicate_username_raises(service, sample_user_data):
    service.register(sample_user_data)
    with pytest.raises(ValueError, match="Username already taken"):
        service.register(UserRegister(email="other@example.com", username="alice", password="pass"))


# ── authenticate ──────────────────────────────────────────────────────────────

def test_authenticate_returns_token(service, sample_user_data):
    service.register(sample_user_data)
    token = service.authenticate("alice", "secret123")
    assert isinstance(token, str)
    assert len(token) > 10


def test_authenticate_wrong_password_raises(service, sample_user_data):
    service.register(sample_user_data)
    with pytest.raises(ValueError, match="Incorrect username or password"):
        service.authenticate("alice", "wrongpassword")


def test_authenticate_unknown_user_raises(service):
    with pytest.raises(ValueError, match="Incorrect username or password"):
        service.authenticate("ghost", "anything")


# ── queries ───────────────────────────────────────────────────────────────────

def test_get_by_username(service, sample_user_data):
    service.register(sample_user_data)
    user = service.get_by_username("alice")
    assert user is not None
    assert user.email == "alice@example.com"


def test_get_by_username_missing_returns_none(service):
    assert service.get_by_username("nobody") is None


def test_get_by_email(service, sample_user_data):
    service.register(sample_user_data)
    user = service.get_by_email("alice@example.com")
    assert user is not None
    assert user.username == "alice"


def test_get_by_id(service, sample_user_data):
    created = service.register(sample_user_data)
    fetched = service.get_by_id(created.id)
    assert fetched.username == "alice"


def test_get_by_id_missing_returns_none(service):
    assert service.get_by_id(9999) is None