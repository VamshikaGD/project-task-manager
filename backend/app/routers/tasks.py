from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.task import TaskActivityRead, TaskCreate, TaskMove, TaskPriority, TaskRead, TaskStatus, TaskUpdate
from app.services import ConflictError, InvalidDataError, NotFoundError
from app.services.task_service import (
    create_task,
    delete_task,
    get_task,
    list_calendar_tasks,
    list_tasks,
    list_task_activity,
    move_task,
    update_task,
)
from app.models import Employee
from app.security import get_current_user, require_admin


router = APIRouter(tags=["tasks"])


@router.get("/tasks/calendar", response_model=list[TaskRead])
def get_calendar_tasks(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    if to_date < from_date:
        raise HTTPException(status_code=422, detail="to must be on or after from")
    tasks = list_calendar_tasks(db, from_date, to_date)
    return tasks if user.role == "admin" else [task for task in tasks if task.assignee_id == user.id]


@router.get("/tasks/{task_id}/activity", response_model=list[TaskActivityRead])
def get_task_activity(task_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    try:
        task = get_task(db, task_id)
        if user.role != "admin" and task.assignee_id != user.id:
            raise HTTPException(status_code=403, detail="This task is not assigned to you")
        return list_task_activity(db, task_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
def add_task(
    project_id: int,
    data: TaskCreate,
    db: Session = Depends(get_db),
    admin: Employee = Depends(require_admin),
):
    try:
        return create_task(db, project_id, data, admin)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except InvalidDataError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
def get_project_tasks(
    project_id: int,
    task_status: TaskStatus | None = Query(None, alias="status"),
    assignee_id: int | None = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
    sort_by: Literal["created_at", "priority", "due_date"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    try:
        if user.role != "admin":
            project_tasks = list_tasks(db, project_id, None, user.id, None, "created_at", "desc")
            if not project_tasks:
                raise HTTPException(status_code=403, detail="This project is not assigned to you")
            assignee_id = user.id
        return list_tasks(
            db,
            project_id,
            task_status,
            assignee_id,
            search,
            sort_by,
            sort_order,
            priority,
        )
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_one_task(task_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    try:
        task = get_task(db, task_id)
        if user.role != "admin" and task.assignee_id != user.id:
            raise HTTPException(status_code=403, detail="This task is not assigned to you")
        return task
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def edit_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    try:
        task = get_task(db, task_id)
        if user.role != "admin":
            if task.assignee_id != user.id:
                raise HTTPException(status_code=403, detail="This task is not assigned to you")
            if set(data.model_dump(exclude_unset=True)) - {"status"}:
                raise HTTPException(status_code=403, detail="Employees can only update task status")
        return update_task(db, task_id, data, user)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except InvalidDataError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.post("/tasks/{task_id}/move", response_model=TaskRead)
def move_one_task(
    task_id: int,
    data: TaskMove,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    try:
        task = get_task(db, task_id)
        if user.role != "admin" and task.assignee_id != user.id:
            raise HTTPException(status_code=403, detail="This task is not assigned to you")
        return move_task(db, task_id, data, user)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_task(task_id: int, db: Session = Depends(get_db), admin: Employee = Depends(require_admin)):
    try:
        delete_task(db, task_id, admin)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
