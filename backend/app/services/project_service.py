from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import utc_now
from app.models import Employee, Project, Task
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.errors import ConflictError, NotFoundError
from app.storage import delete_stored_files


def list_projects(db: Session, archived: bool = False) -> list[Project]:
    query = db.query(Project).options(joinedload(Project.archived_by_user))
    if archived:
        return query.filter(Project.archived_at.is_not(None)).order_by(Project.archived_at.desc()).all()
    return query.filter(Project.archived_at.is_(None)).order_by(Project.created_at.desc()).all()


def count_tasks(db: Session, employee_id: int | None = None) -> dict[int, tuple[int, int]]:
    """Total and completed tasks by project id. With an employee, only their own tasks."""
    query = db.query(
        Task.project_id,
        func.count(Task.id),
        func.sum(case((Task.status == "Completed", 1), else_=0)),
    )
    if employee_id is not None:
        query = query.filter(Task.assignee_id == employee_id)
    return {project_id: (total, completed) for project_id, total, completed in query.group_by(Task.project_id)}


def ensure_not_archived(project: Project) -> None:
    """Every change to a project or its contents must call this first."""
    if project.archived_at is not None:
        raise ConflictError("This project is archived and read-only")


def get_project(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise NotFoundError(f"Project {project_id} was not found")
    return project


def get_project_members(db: Session, project_id: int) -> list[Employee]:
    """The one rule for project members: admins, plus employees with a task in
    the project. Deactivated users are left out."""
    task_assignees = select(Task.assignee_id).where(Task.project_id == project_id)
    return (
        db.query(Employee)
        .filter(Employee.is_active, or_(Employee.role == "admin", Employee.id.in_(task_assignees)))
        .order_by(Employee.name)
        .all()
    )


def is_project_member(db: Session, project_id: int, user: Employee) -> bool:
    return any(member.id == user.id for member in get_project_members(db, project_id))


def create_project(db: Session, data: ProjectCreate) -> Project:
    project = Project(name=data.name, description=data.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def update_project(
    db: Session, project_id: int, data: ProjectUpdate
) -> Project:
    project = get_project(db, project_id)
    ensure_not_archived(project)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


def archive_project(db: Session, project_id: int, user: Employee) -> Project:
    project = get_project(db, project_id)
    if project.archived_at is not None:
        raise ConflictError("This project is already archived")
    project.archived_at = utc_now()
    project.archived_by = user.id
    db.commit()
    db.refresh(project)
    return project


def restore_project(db: Session, project_id: int) -> Project:
    project = get_project(db, project_id)
    if project.archived_at is None:
        raise ConflictError("This project is not archived")
    project.archived_at = None
    project.archived_by = None
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: int) -> None:
    project = get_project(db, project_id)
    ensure_not_archived(project)
    # Includes the files of the project's tasks.
    storage_keys = [attachment.storage_key for attachment in project.attachments]
    db.delete(project)
    db.commit()
    delete_stored_files(storage_keys)
