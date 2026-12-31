from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Employee
from app.schemas.notification import NotificationRead, UnreadCount
from app.security import get_current_user
from app.services import NotFoundError
from app.services.notification_service import (
    count_unread,
    get_notification,
    list_notifications,
    mark_all_read,
    mark_read,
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


@router.post("/{notification_id}/read", response_model=NotificationRead)
def read_one(notification_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    try:
        notification = get_notification(db, notification_id)
        if notification.user_id != user.id:
            raise HTTPException(status_code=403, detail="This notification is not yours")
        return mark_read(db, notification)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
