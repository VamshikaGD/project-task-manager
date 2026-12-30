from datetime import date

from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, joinedload

from app.models import Employee, Project, Task, TaskActivity
from app.schemas.task import TaskCreate, TaskMove, TaskUpdate
from app.services.errors import ConflictError, NotFoundError
from app.services.project_service import ensure_not_archived


def _get_project(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise NotFoundError(f"Project {project_id} was not found")
    return project


def _get_employee(db: Session, employee_id: int) -> Employee:
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if employee is None:
        raise NotFoundError(f"Employee {employee_id} was not found")
    return employee


def _get_task(db: Session, task_id: int) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise NotFoundError(f"Task {task_id} was not found")
    return task


def _next_position(db: Session, project_id: int, status: str) -> int:
    """Position after the last card of a board column."""
    last = (
        db.query(func.max(Task.position))
        .filter(Task.project_id == project_id, Task.status == status)
        .scalar()
    )
    return 0 if last is None else last + 1


def create_task(db: Session, project_id: int, data: TaskCreate) -> Task:
    ensure_not_archived(_get_project(db, project_id))
    if data.assignee_id is not None:
        _get_employee(db, data.assignee_id)

    task = Task(
        project_id=project_id,
        assignee_id=data.assignee_id,
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        position=_next_position(db, project_id, data.status),
        due_date=data.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    _record_activity(db, task.id, "created", "Task created")
    return task


def get_task(db: Session, task_id: int) -> Task:
    return _get_task(db, task_id)


def update_task(db: Session, task_id: int, data: TaskUpdate) -> Task:
    task = _get_task(db, task_id)
    ensure_not_archived(task.project)
    values = data.model_dump(exclude_unset=True)
    if "assignee_id" in values and values["assignee_id"] is not None:
        _get_employee(db, values["assignee_id"])

    if "status" in values and values["status"] != task.status:
        task.position = _next_position(db, task.project_id, values["status"])

    changes = []
    for field, value in values.items():
        previous = getattr(task, field)
        if previous != value:
            if field == "status":
                changes.append(("status", f"Status changed from {previous} to {value}"))
            elif field == "assignee_id":
                old_name = task.assignee.name if task.assignee else "Unassigned"
                new_employee = _get_employee(db, value) if value is not None else None
                new_name = new_employee.name if new_employee else "Unassigned"
                changes.append(("assignment", f"Assignee changed from {old_name} to {new_name}"))
            else:
                changes.append(("updated", f"{field.replace('_', ' ').capitalize()} updated"))
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    for action, details in changes:
        _record_activity(db, task.id, action, details)
    return task


def move_task(db: Session, task_id: int, data: TaskMove) -> Task:
    task = _get_task(db, task_id)
    # Lock the project row, so two moves at the same time cannot mix up the order.
    db.refresh(task.project, with_for_update=True)
    db.refresh(task)
    ensure_not_archived(task.project)

    # Always use the whole column, including cards the user's filter hides.
    column = (
        db.query(Task)
        .filter(Task.project_id == task.project_id, Task.status == data.status, Task.id != task.id)
        .order_by(Task.position, Task.id)
        .all()
    )
    index = len(column)
    if data.before_id is not None:
        ids = [card.id for card in column]
        if data.before_id not in ids:
            raise ConflictError("The board has changed. Reload the page and try again")
        index = ids.index(data.before_id)
    column.insert(index, task)

    previous = task.status
    task.status = data.status
    for position, card in enumerate(column):
        if card is task:
            task.position = position
        elif card.position != position:
            # Moving one card is not an update of the others, so keep their updated_at.
            db.query(Task).filter(Task.id == card.id).update(
                {Task.position: position, Task.updated_at: Task.updated_at},
                synchronize_session=False,
            )
    db.commit()
    if previous != data.status:
        _record_activity(db, task.id, "status", f"Status changed from {previous} to {data.status}")
    db.refresh(task)
    return task


def _record_activity(db: Session, task_id: int, action: str, details: str) -> None:
    db.add(TaskActivity(task_id=task_id, action=action, details=details))
    db.commit()


def list_task_activity(db: Session, task_id: int) -> list[TaskActivity]:
    _get_task(db, task_id)
    return (
        db.query(TaskActivity)
        .filter(TaskActivity.task_id == task_id)
        .order_by(TaskActivity.created_at.desc(), TaskActivity.id.desc())
        .all()
    )


def list_calendar_tasks(db: Session, from_date: date, to_date: date) -> list[Task]:
    return (
        db.query(Task)
        .options(joinedload(Task.assignee))
        .join(Task.project)
        .filter(Project.archived_at.is_(None))
        .filter(Task.due_date.is_not(None), Task.due_date >= from_date, Task.due_date <= to_date)
        .order_by(Task.due_date.asc(), Task.priority.asc())
        .all()
    )


def delete_task(db: Session, task_id: int) -> None:
    task = _get_task(db, task_id)
    ensure_not_archived(task.project)
    db.delete(task)
    db.commit()


def list_tasks(
    db: Session,
    project_id: int,
    status: str | None,
    assignee_id: int | None,
    search: str | None,
    sort_by: str,
    sort_order: str,
    priority: str | None = None,
) -> list[Task]:
    _get_project(db, project_id)
    if assignee_id is not None:
        _get_employee(db, assignee_id)

    query = (
        db.query(Task)
        .options(joinedload(Task.assignee))
        .filter(Task.project_id == project_id)
    )
    if status is not None:
        query = query.filter(Task.status == status)
    if assignee_id is not None:
        query = query.filter(Task.assignee_id == assignee_id)
    if priority is not None:
        query = query.filter(Task.priority == priority)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(Task.title.ilike(pattern), Task.description.ilike(pattern))
        )

    if sort_by == "priority":
        priority_rank = case(
            {"High": 3, "Medium": 2, "Low": 1},
            value=Task.priority,
        )
        order_column = priority_rank
    elif sort_by == "due_date":
        order_column = Task.due_date
    else:
        order_column = Task.created_at

    if sort_order == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())
    return query.all()
