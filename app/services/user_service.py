"""
UserService
-----------
All business logic for user accounts lives here.
Routers call this service and only deal with HTTP concerns (status codes,
request/response shapes). This service raises ValueError for domain errors,
which routers translate into HTTPExceptions.
"""
from datetime import timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import UserModel
from app.schemas import UserRegister


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ── Queries ───────────────────────────────────────────────────────────────

    def get_by_id(self, user_id: int) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.id == user_id).first()

    def get_by_username(self, username: str) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.username == username).first()

    def get_by_email(self, email: str) -> Optional[UserModel]:
        return self.db.query(UserModel).filter(UserModel.email == email).first()

    # ── Commands ──────────────────────────────────────────────────────────────

    def register(self, data: UserRegister) -> UserModel:
        """
        Create a new user account.

        Raises:
            ValueError: if email or username is already taken.
        """
        if self.get_by_email(data.email):
            raise ValueError("Email already registered")
        if self.get_by_username(data.username):
            raise ValueError("Username already taken")

        user = UserModel(
            email=data.email,
            username=data.username,
            hashed_pw=hash_password(data.password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate(self, username: str, password: str) -> str:
        """
        Verify credentials and return a signed JWT access token.

        Raises:
            ValueError: if credentials are invalid.
        """
        user = self.get_by_username(username)
        if not user or not verify_password(password, user.hashed_pw):
            raise ValueError("Incorrect username or password")

        return create_access_token(
            data={"sub": user.username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        )