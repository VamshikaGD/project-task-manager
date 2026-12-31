from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Attachment, Employee, Project, Task
from app.schemas.attachment import AttachmentRead
from app.security import get_current_user
from app.services import ConflictError, InvalidDataError, NotFoundError
from app.services.attachment_service import (
    MAX_FILE_SIZE,
    can_use_files,
    create_attachment,
    delete_attachment,
    get_attachment,
    get_file_path,
    list_project_attachments,
    list_task_attachments,
)
from app.services.project_service import get_project
from app.services.task_service import get_task


router = APIRouter(tags=["attachments"])


async def read_upload(request: Request) -> bytes:
    """The request body is the file itself. Stop reading once it passes the limit."""
    content = bytearray()
    async for chunk in request.stream():
        content += chunk
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="The file is too large. The limit is 10 MB")
    return bytes(content)


def check_access(db: Session, project_id: int, task: Task | None, user: Employee) -> None:
    if not can_use_files(db, project_id, task, user):
        raise HTTPException(status_code=403, detail="You do not have access to these files")


def load_project(db: Session, project_id: int, user: Employee) -> Project:
    try:
        project = get_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    check_access(db, project_id, None, user)
    return project


def load_task(db: Session, task_id: int, user: Employee) -> Task:
    try:
        task = get_task(db, task_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    check_access(db, task.project_id, task, user)
    return task


def load_attachment(db: Session, attachment_id: int, user: Employee) -> Attachment:
    try:
        attachment = get_attachment(db, attachment_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    check_access(db, attachment.project_id, attachment.task, user)
    return attachment


def save_upload(
    db: Session, project: Project, task: Task | None, name: str, content: bytes, user: Employee
) -> Attachment:
    try:
        return create_attachment(db, project, task, name, content, user)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except InvalidDataError as error:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(error))


@router.get("/projects/{project_id}/attachments", response_model=list[AttachmentRead])
def get_project_files(
    project_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)
):
    load_project(db, project_id, user)
    return list_project_attachments(db, project_id, user)


# In both upload routes, user comes before content, so nobody can upload without logging in.
@router.post(
    "/projects/{project_id}/attachments",
    response_model=AttachmentRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_project_file(
    project_id: int,
    name: str,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
    content: bytes = Depends(read_upload),
):
    project = load_project(db, project_id, user)
    return save_upload(db, project, None, name, content, user)


@router.get("/tasks/{task_id}/attachments", response_model=list[AttachmentRead])
def get_task_files(task_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    load_task(db, task_id, user)
    return list_task_attachments(db, task_id)


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=AttachmentRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_task_file(
    task_id: int,
    name: str,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
    content: bytes = Depends(read_upload),
):
    task = load_task(db, task_id, user)
    return save_upload(db, task.project, task, name, content, user)


@router.get("/attachments/{attachment_id}/download")
def download_file(attachment_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    attachment = load_attachment(db, attachment_id, user)
    try:
        path = get_file_path(attachment)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    return FileResponse(
        path,
        media_type=attachment.content_type,
        filename=attachment.name,
        # nosniff: the browser must trust our type. no-store: ask for permission every time.
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_file(attachment_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    attachment = load_attachment(db, attachment_id, user)
    if user.role != "admin" and attachment.uploader_id != user.id:
        raise HTTPException(status_code=403, detail="Only the uploader or an admin can delete this file")
    try:
        delete_attachment(db, attachment)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
