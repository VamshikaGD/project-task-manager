from sqlalchemy import case, or_
from sqlalchemy.orm import Session

from app.models import Employee, Project, Task
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.errors import NotFoundError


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


def create_task(db: Session, project_id: int, data: TaskCreate) -> Task:
    _get_project(db, project_id)
    if data.assignee_id is not None:
        _get_employee(db, data.assignee_id)

    task = Task(
        project_id=project_id,
        assignee_id=data.assignee_id,
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: int) -> Task:
    return _get_task(db, task_id)


def update_task(db: Session, task_id: int, data: TaskUpdate) -> Task:
    task = _get_task(db, task_id)
    values = data.model_dump(exclude_unset=True)
    if "assignee_id" in values and values["assignee_id"] is not None:
        _get_employee(db, values["assignee_id"])

    for field, value in values.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> None:
    task = _get_task(db, task_id)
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
) -> list[Task]:
    _get_project(db, project_id)
    if assignee_id is not None:
        _get_employee(db, assignee_id)

    query = db.query(Task).filter(Task.project_id == project_id)
    if status is not None:
        query = query.filter(Task.status == status)
    if assignee_id is not None:
        query = query.filter(Task.assignee_id == assignee_id)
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
    else:
        order_column = Task.created_at

    if sort_order == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())
    return query.all()
