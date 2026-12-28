from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services import NotFoundError
from app.services.task_service import (
    create_task,
    delete_task,
    get_task,
    list_tasks,
    update_task,
)


router = APIRouter(tags=["tasks"])


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
def add_task(
    project_id: int,
    data: TaskCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_task(db, project_id, data)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def get_project_tasks(
    project_id: int,
    task_status: Literal["Todo", "In Progress", "Completed"] | None = Query(
        None, alias="status"
    ),
    assignee_id: int | None = None,
    search: str | None = None,
    sort_by: Literal["created_at", "priority"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    db: Session = Depends(get_db),
):
    try:
        return list_tasks(
            db,
            project_id,
            task_status,
            assignee_id,
            search,
            sort_by,
            sort_order,
        )
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_one_task(task_id: int, db: Session = Depends(get_db)):
    try:
        return get_task(db, task_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def edit_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_task(db, task_id, data)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_task(task_id: int, db: Session = Depends(get_db)):
    try:
        delete_task(db, task_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
