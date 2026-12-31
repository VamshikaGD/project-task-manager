from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Employee
from app.schemas.notification import AnnouncementCreate, AnnouncementSent, NotificationRead, UnreadCount
from app.security import get_current_user, require_admin
from app.services import InvalidDataError, NotFoundError
from app.services.notification_service import (
    count_unread,
    get_notification,
    list_notifications,
    mark_all_read,
    mark_read,
    send_announcement,
)


router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
def get_notifications(
    before_id: int | None = None,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    return list_notifications(db, user.id, before_id)


@router.get("/unread-count", response_model=UnreadCount)
def get_unread_count(db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    return UnreadCount(unread=count_unread(db, user.id))


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def read_all(db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    mark_all_read(db, user.id)


@router.post("/announcements", response_model=AnnouncementSent, status_code=status.HTTP_201_CREATED)
def announce(data: AnnouncementCreate, db: Session = Depends(get_db), admin: Employee = Depends(require_admin)):
    try:
        return AnnouncementSent(sent=send_announcement(db, data, admin))
    except InvalidDataError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.post("/{notification_id}/read", response_model=NotificationRead)
def read_one(notification_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    try:
        notification = get_notification(db, notification_id)
        if notification.user_id != user.id:
            raise HTTPException(status_code=403, detail="This notification is not yours")
        return mark_read(db, notification)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
