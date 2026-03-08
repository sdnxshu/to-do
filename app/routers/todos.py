from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import UserModel
from app.schemas import TodoCreate, TodoResponse, TodoUpdate
from app.services.todo_service import TodoService

router = APIRouter(prefix="/todos", tags=["Todos"])


def get_todo_service(db: Session = Depends(get_db)) -> TodoService:
    return TodoService(db)


@router.post("", response_model=TodoResponse, status_code=201)
def create_todo(
    todo: TodoCreate,
    service: TodoService = Depends(get_todo_service),
    current_user: UserModel = Depends(get_current_user),
):
    return service.create(todo, owner_id=current_user.id)


@router.get("", response_model=List[TodoResponse])
def get_todos(
    completed: Optional[bool] = None,
    service: TodoService = Depends(get_todo_service),
    current_user: UserModel = Depends(get_current_user),
):
    return service.get_all(owner_id=current_user.id, completed=completed)


@router.get("/{todo_id}", response_model=TodoResponse)
def get_todo(
    todo_id: int,
    service: TodoService = Depends(get_todo_service),
    current_user: UserModel = Depends(get_current_user),
):
    try:
        return service.get_one(todo_id, owner_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{todo_id}", response_model=TodoResponse)
def update_todo(
    todo_id: int,
    updates: TodoUpdate,
    service: TodoService = Depends(get_todo_service),
    current_user: UserModel = Depends(get_current_user),
):
    try:
        return service.update(todo_id, owner_id=current_user.id, updates=updates)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{todo_id}")
def delete_todo(
    todo_id: int,
    service: TodoService = Depends(get_todo_service),
    current_user: UserModel = Depends(get_current_user),
):
    try:
        service.delete(todo_id, owner_id=current_user.id)
        return {"message": f"Todo {todo_id} deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))