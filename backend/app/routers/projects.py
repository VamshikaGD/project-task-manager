from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.project import (
    ProjectCreate,
    ProjectDetail,
    ProjectRead,
    ProjectUpdate,
)
from app.services import NotFoundError
from app.services.project_service import (
    create_project,
    delete_project,
    get_project,
    list_projects,
    update_project,
)


router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
def get_projects(db: Session = Depends(get_db)):
    return list_projects(db)


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def add_project(data: ProjectCreate, db: Session = Depends(get_db)):
    return create_project(db, data)


@router.get("/{project_id}", response_model=ProjectDetail)
def get_one_project(project_id: int, db: Session = Depends(get_db)):
    try:
        return get_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.patch("/{project_id}", response_model=ProjectRead)
def edit_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_project(db, project_id, data)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_project(project_id: int, db: Session = Depends(get_db)):
    try:
        delete_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
