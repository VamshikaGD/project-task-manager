from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectListItem,
    ProjectRead,
    ProjectUpdate,
)
from app.services import ConflictError, NotFoundError
from app.services.project_service import (
    archive_project,
    count_tasks,
    create_project,
    delete_project,
    get_project,
    list_projects,
    restore_project,
    update_project,
)
from app.models import Employee
from app.security import get_current_user, require_admin


router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectListItem])
def get_projects(
    archived: bool = False,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    projects = list_projects(db, archived)
    if user.role == "admin":
        counts = count_tasks(db)
    else:
        counts = count_tasks(db, user.id)
        projects = [project for project in projects if project.id in counts]

    items = []
    for project in projects:
        total, completed = counts.get(project.id, (0, 0))
        details = ProjectRead.model_validate(project).model_dump()
        items.append(ProjectListItem(**details, total_tasks=total, completed_tasks=completed))
    return items


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def add_project(data: ProjectCreate, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    return create_project(db, data)


@router.get("/{project_id}", response_model=ProjectDetail)
def get_one_project(project_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    try:
        project = get_project(db, project_id)
        if user.role != "admin" and not any(task.assignee_id == user.id for task in project.tasks):
            raise HTTPException(status_code=403, detail="This project is not assigned to you")
        if user.role == "admin":
            return project
        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "created_at": project.created_at,
            "archived_at": project.archived_at,
            "archived_by_name": project.archived_by_name,
            "tasks": [task for task in project.tasks if task.assignee_id == user.id],
        }
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch("/{project_id}", response_model=ProjectRead)
def edit_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    try:
        return update_project(db, project_id, data)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post("/{project_id}/archive", response_model=ProjectRead)
def archive(project_id: int, db: Session = Depends(get_db), admin: Employee = Depends(require_admin)):
    try:
        return archive_project(db, project_id, admin)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post("/{project_id}/restore", response_model=ProjectRead)
def restore(project_id: int, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    try:
        return restore_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project(project_id: int, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    try:
        delete_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
