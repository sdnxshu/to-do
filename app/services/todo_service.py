"""
TodoService
-----------
All business logic for todos lives here.
Routers call this service and only deal with HTTP concerns.
This service raises ValueError for domain errors (not found, wrong owner),
which routers translate into HTTPExceptions.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import TodoModel
from app.schemas import TodoCreate, TodoUpdate


class TodoService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ── Private helpers ───────────────────────────────────────────────────────

    def _get_owned(self, todo_id: int, owner_id: int) -> TodoModel:
        """
        Fetch a todo that belongs to owner_id.

        Raises:
            ValueError: if not found or belongs to another user.
        """
        todo = (
            self.db.query(TodoModel)
            .filter(TodoModel.id == todo_id, TodoModel.owner_id == owner_id)
            .first()
        )
        if not todo:
            raise ValueError("Todo not found")
        return todo

    # ── Queries ───────────────────────────────────────────────────────────────

    def get_all(self, owner_id: int, completed: Optional[bool] = None) -> List[TodoModel]:
        """Return all todos for a user, optionally filtered by completion status."""
        query = self.db.query(TodoModel).filter(TodoModel.owner_id == owner_id)
        if completed is not None:
            query = query.filter(TodoModel.completed == completed)
        return query.all()

    def get_one(self, todo_id: int, owner_id: int) -> TodoModel:
        """
        Return a single todo owned by owner_id.

        Raises:
            ValueError: if not found.
        """
        return self._get_owned(todo_id, owner_id)

    # ── Commands ──────────────────────────────────────────────────────────────

    def create(self, data: TodoCreate, owner_id: int) -> TodoModel:
        """Create and persist a new todo."""
        todo = TodoModel(**data.model_dump(), owner_id=owner_id)
        self.db.add(todo)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    def update(self, todo_id: int, owner_id: int, updates: TodoUpdate) -> TodoModel:
        """
        Partially update a todo.

        Raises:
            ValueError: if not found.
        """
        todo = self._get_owned(todo_id, owner_id)
        for field, value in updates.model_dump(exclude_unset=True).items():
            setattr(todo, field, value)
        self.db.commit()
        self.db.refresh(todo)
        return todo

    def delete(self, todo_id: int, owner_id: int) -> None:
        """
        Delete a todo.

        Raises:
            ValueError: if not found.
        """
        todo = self._get_owned(todo_id, owner_id)
        self.db.delete(todo)
        self.db.commit()