from sqlalchemy.orm import Session

from app.models import Employee, Notification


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
