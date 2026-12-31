import re

from sqlalchemy.orm import Session, joinedload

from app.models import Employee, Issue, IssueActivity, IssueComment, Task
from app.schemas.issue import IssueCreate, IssueUpdate
from app.services.errors import ConflictError, InvalidDataError, NotFoundError
from app.services.notification_service import get_admins, notify
from app.services.project_service import (
    ensure_not_archived,
    get_project,
    get_project_members,
    is_project_member,
)


def list_issues(db: Session, project_id: int) -> list[Issue]:
    return (
        db.query(Issue)
        .options(joinedload(Issue.reporter), joinedload(Issue.assignee))
        .filter(Issue.project_id == project_id)
        .order_by(Issue.id.desc())
        .all()
    )


def get_issue(db: Session, issue_id: int) -> Issue:
    issue = db.query(Issue).filter(Issue.id == issue_id).first()
    if issue is None:
        raise NotFoundError(f"Issue {issue_id} was not found")
    return issue


def can_open_issue(db: Session, issue: Issue, user: Employee) -> bool:
    """The one rule for opening an issue: project members, plus its current assignee.

    An assignee from outside the project gets this issue only, not the project.
    """
    return issue.assignee_id == user.id or is_project_member(db, issue.project_id, user)


def _get_assignee(db: Session, assignee_id: int | None) -> Employee | None:
    if assignee_id is None:
        return None
    assignee = db.query(Employee).filter(Employee.id == assignee_id, Employee.is_active).first()
    if assignee is None:
        raise InvalidDataError("An issue can only be assigned to an active employee or admin")
    return assignee


def _record_activity(db: Session, issue: Issue, details: str, actor: Employee) -> None:
    """Saved together with the change by the caller's db.commit()."""
    db.add(IssueActivity(issue_id=issue.id, actor_id=actor.id, details=details))


def _notify_assigned(db: Session, issue: Issue, assignee: Employee | None, actor: Employee) -> None:
    message = f'{actor.name} assigned you to issue "{issue.title}"'
    notify(db, [assignee], message, f"#/issues/{issue.id}", actor)


def create_issue(db: Session, project_id: int, data: IssueCreate, actor: Employee) -> Issue:
    project = get_project(db, project_id)
    ensure_not_archived(project)
    assignee = _get_assignee(db, data.assignee_id)
    task = None
    if data.task_id is not None:
        task = db.query(Task).filter(Task.id == data.task_id, Task.project_id == project_id).first()
        if task is None:
            raise InvalidDataError("The linked task must belong to the same project")
        if actor.role != "admin" and task.assignee_id != actor.id:
            raise InvalidDataError("You can only link an issue to your own tasks")

    issue = Issue(
        project_id=project_id,
        task_id=data.task_id,
        reporter_id=actor.id,
        assignee_id=data.assignee_id,
        title=data.title,
        description=data.description,
        severity=data.severity,
        status="Open",
    )
    db.add(issue)
    db.flush()  # Gives the issue its id, which the history and links need.
    _record_activity(db, issue, "Issue raised", actor)
    if assignee:
        _record_activity(db, issue, f"Assigned to {assignee.name}", actor)
        _notify_assigned(db, issue, assignee, actor)

    # The issue's assignee already got a message above.
    others = [*get_admins(db), task.assignee if task else None]
    others = [user for user in others if user and user.id != issue.assignee_id]
    message = f'{actor.name} raised issue "{issue.title}" in {project.name}'
    notify(db, others, message, f"#/issues/{issue.id}", actor)
    db.commit()
    db.refresh(issue)
    return issue


def update_issue(db: Session, issue: Issue, data: IssueUpdate, actor: Employee) -> Issue:
    ensure_not_archived(issue.project)
    values = data.model_dump(exclude_unset=True)

    if "assignee_id" in values and values["assignee_id"] != issue.assignee_id:
        assignee = _get_assignee(db, values["assignee_id"])
        old_name = issue.assignee_name or "Unassigned"
        new_name = assignee.name if assignee else "Unassigned"
        issue.assignee_id = values["assignee_id"]
        _record_activity(db, issue, f"Assignee changed from {old_name} to {new_name}", actor)
        _notify_assigned(db, issue, assignee, actor)

    if "status" in values and values["status"] != issue.status:
        _record_activity(db, issue, f"Status changed from {issue.status} to {values['status']}", actor)
        issue.status = values["status"]

    db.commit()
    db.refresh(issue)
    return issue


def reopen_issue(db: Session, issue: Issue, actor: Employee) -> Issue:
    if issue.status not in ("Resolved", "Closed"):
        raise ConflictError("Only resolved and closed issues can be reopened")
    return update_issue(db, issue, IssueUpdate(status="Open"), actor)


def find_mentioned(body: str, people: list[Employee]) -> list[Employee]:
    """The people whose "@Name" is in the text."""
    mentioned = []
    # Longest names first, so "@Ann Lee" does not also count as "@Ann".
    for name in sorted({person.name for person in people}, key=len, reverse=True):
        body, count = re.subn(rf"(?<!\w)@{re.escape(name)}(?!\w)", " ", body, flags=re.IGNORECASE)
        if count:
            mentioned += [person for person in people if person.name == name]
    return mentioned


def add_comment(db: Session, issue: Issue, body: str, actor: Employee) -> Issue:
    ensure_not_archived(issue.project)
    db.add(IssueComment(issue_id=issue.id, author_id=actor.id, body=body))
    _record_activity(db, issue, "Comment added", actor)
    people = get_project_members(db, issue.project_id)
    if issue.assignee and issue.assignee not in people:
        people.append(issue.assignee)
    mentioned = find_mentioned(body, people)
    message = f'{actor.name} mentioned you in issue "{issue.title}"'
    notify(db, mentioned, message, f"#/issues/{issue.id}", actor)
    db.commit()
    db.refresh(issue)
    return issue


def unlink_task(db: Session, task: Task, actor: Employee) -> None:
    """Keep the issues of a task that is being deleted, and only remove the link."""
    for issue in list(task.issues):
        issue.task = None
        _record_activity(db, issue, "Link removed because the task was deleted", actor)
