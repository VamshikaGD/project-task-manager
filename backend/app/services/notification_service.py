from sqlalchemy.orm import Query, Session

from app.database import utc_now
from app.models import Employee, Notification
from app.services.errors import NotFoundError

PAGE_SIZE = 50


def notify(
    db: Session,
    users: list[Employee | None],
    message: str,
    link: str,
    actor: Employee,
) -> None:
    """Add one notification for each user. The caller saves them with db.commit().

    Skips empty values, deactivated users, duplicates and the actor, who is the
    person that made the change.
    """
    recipient_ids = {user.id for user in users if user and user.is_active and user.id != actor.id}
    for user_id in recipient_ids:
        db.add(Notification(user_id=user_id, message=message, link=link))


def get_admins(db: Session) -> list[Employee]:
    return db.query(Employee).filter(Employee.role == "admin").all()


def list_notifications(db: Session, user_id: int, before_id: int | None = None) -> list[Notification]:
    """Newest first, one page at a time. before_id gives the next, older page."""
    query = db.query(Notification).filter(Notification.user_id == user_id)
    if before_id is not None:
        query = query.filter(Notification.id < before_id)
    return query.order_by(Notification.id.desc()).limit(PAGE_SIZE).all()


def _unread(db: Session, user_id: int) -> Query:
    return db.query(Notification).filter(
        Notification.user_id == user_id, Notification.read_at.is_(None)
    )


def count_unread(db: Session, user_id: int) -> int:
    return _unread(db, user_id).count()


def get_notification(db: Session, notification_id: int) -> Notification:
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if notification is None:
        raise NotFoundError(f"Notification {notification_id} was not found")
    return notification


def mark_read(db: Session, notification: Notification) -> Notification:
    if notification.read_at is None:
        notification.read_at = utc_now()
        db.commit()
        db.refresh(notification)
    return notification


def mark_all_read(db: Session, user_id: int) -> None:
    _unread(db, user_id).update({"read_at": utc_now()})
    db.commit()
