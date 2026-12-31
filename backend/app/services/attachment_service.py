from pathlib import Path

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models import Attachment, Employee, Project, Task
from app.services.errors import InvalidDataError, NotFoundError
from app.services.project_service import ensure_not_archived, is_project_member
from app.storage import delete_stored_files, get_stored_path, store_file

MAX_FILE_SIZE = 10 * 1024 * 1024


def detect_type(content: bytes) -> str:
    """Find the type from the first bytes. The name and browser type can be faked."""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    raise InvalidDataError("Only PNG, JPEG, WebP and PDF files are allowed")


def can_use_files(db: Session, project_id: int, task: Task | None, user: Employee) -> bool:
    """The one rule for files. Task files: admins and the task's assignee.
    Project files: every project member."""
    if task is not None:
        return user.role == "admin" or task.assignee_id == user.id
    return is_project_member(db, project_id, user)


def list_project_attachments(db: Session, project_id: int, user: Employee) -> list[Attachment]:
    """Project files and task files. Employees get only the files of their own tasks."""
    query = (
        db.query(Attachment)
        .options(joinedload(Attachment.uploader), joinedload(Attachment.task))
        .outerjoin(Attachment.task)
        .filter(Attachment.project_id == project_id)
    )
    if user.role != "admin":
        query = query.filter(or_(Attachment.task_id.is_(None), Task.assignee_id == user.id))
    return query.order_by(Attachment.id.desc()).all()


def list_task_attachments(db: Session, task_id: int) -> list[Attachment]:
    return (
        db.query(Attachment)
        .options(joinedload(Attachment.uploader), joinedload(Attachment.task))
        .filter(Attachment.task_id == task_id)
        .order_by(Attachment.id.desc())
        .all()
    )


def get_attachment(db: Session, attachment_id: int) -> Attachment:
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if attachment is None:
        raise NotFoundError(f"File {attachment_id} was not found")
    return attachment


def get_file_path(attachment: Attachment) -> Path:
    path = get_stored_path(attachment.storage_key)
    if not path.is_file():
        raise NotFoundError("The stored file is missing")
    return path


def create_attachment(
    db: Session, project: Project, task: Task | None, name: str, content: bytes, user: Employee
) -> Attachment:
    ensure_not_archived(project)
    content_type = detect_type(content)
    # Remove hidden characters, such as line breaks, and fit the name in its column.
    name = "".join(char for char in name if char.isprintable()).strip()[:255] or "file"

    storage_key = store_file(content)
    attachment = Attachment(
        project_id=project.id,
        task_id=task.id if task else None,
        uploader_id=user.id,
        name=name,
        content_type=content_type,
        size=len(content),
        storage_key=storage_key,
    )
    db.add(attachment)
    try:
        db.commit()
    except Exception:
        # Do not leave a stored file without a row.
        delete_stored_files([storage_key])
        raise
    db.refresh(attachment)
    return attachment


def delete_attachment(db: Session, attachment: Attachment) -> None:
    ensure_not_archived(attachment.project)
    storage_key = attachment.storage_key
    db.delete(attachment)
    db.commit()
    delete_stored_files([storage_key])
