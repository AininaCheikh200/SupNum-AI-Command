"""Task management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from typing import Annotated

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["tasks"])


class TaskCreate(BaseModel):
    status: str = Field(default="queued")
    data: dict = Field(default_factory=dict)


class TaskResponse(BaseModel):
    task: dict


class TaskListResponse(BaseModel):
    tasks: list[dict]
    total: int


@router.get(
    "/tasks",
    response_model=TaskListResponse,
    summary="List all tasks",
)
def list_tasks(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> TaskListResponse:
    """List all tasks."""
    tasks = store.list_tasks()
    return TaskListResponse(tasks=tasks, total=len(tasks))


@router.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
)
def create_task(
    request: TaskCreate,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> TaskResponse:
    """Create a new task."""
    import secrets
    task_id = f"task_{secrets.token_hex(12)}"
    store.insert_task(task_id, request.data, request.status)
    task = store.get_task(task_id)
    return TaskResponse(task=task)


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Get task by ID",
)
def get_task(
    task_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> TaskResponse:
    """Get a task by ID."""
    task = store.get_task(task_id)
    if not task:
        raise ApiProblem(404, "TASK_NOT_FOUND", "Task not found")
    return TaskResponse(task=task)