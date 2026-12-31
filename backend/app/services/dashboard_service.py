from collections import Counter
from datetime import date, timedelta
from typing import get_args

from sqlalchemy import func
from sqlalchemy.orm import Query, Session, joinedload

from app.models import Employee, Issue, Project, Task
from app.schemas.dashboard import (
    AdminDashboard,
    DashboardIssue,
    DashboardTask,
    EmployeeDashboard,
    PersonWorkload,
    ProjectProgress,
    SeverityCount,
    StatusCount,
)
from app.schemas.issue import IssueSeverity
from app.schemas.task import TaskRead, TaskStatus
from app.services.notification_service import list_notifications
from app.services.project_service import count_tasks, list_projects

DUE_SOON_DAYS = 3
RECENT_NOTIFICATIONS = 5


# Every number starts from one of these two, so archived projects are never counted.
def _tasks(db: Session, *columns) -> Query:
    return db.query(*(columns or [Task])).join(Task.project).filter(Project.archived_at.is_(None))


def _open_issues(db: Session, *columns) -> Query:
    """Open means the status is Open or In Progress."""
    return (
        db.query(*(columns or [Issue]))
        .join(Issue.project)
        .filter(Project.archived_at.is_(None), Issue.status.in_(["Open", "In Progress"]))
    )


def _count_statuses(counts: dict[str, int]) -> list[StatusCount]:
    """Every status in board order, including those with no tasks."""
    return [StatusCount(status=status, count=counts.get(status, 0)) for status in get_args(TaskStatus)]


def get_admin_dashboard(db: Session, today: date) -> AdminDashboard:
    projects = list_projects(db)
    task_counts = count_tasks(db)
    by_status = dict(_tasks(db, Task.status, func.count(Task.id)).group_by(Task.status).all())
    by_severity = dict(_open_issues(db, Issue.severity, func.count(Issue.id)).group_by(Issue.severity).all())
    open_by_person = dict(
        _tasks(db, Task.assignee_id, func.count(Task.id))
        .filter(Task.status != "Completed")
        .group_by(Task.assignee_id)
        .all()
    )
    people = db.query(Employee).filter(Employee.is_active).order_by(Employee.name).all()
    workload = [
        PersonWorkload(id=person.id, name=person.name, open_tasks=open_by_person.get(person.id, 0))
        for person in people
    ]

    return AdminDashboard(
        active_projects=len(projects),
        total_tasks=sum(by_status.values()),
        overdue_tasks=_tasks(db).filter(Task.status != "Completed", Task.due_date < today).count(),
        open_issues=sum(by_severity.values()),
        tasks_by_status=_count_statuses(by_status),
        open_issues_by_severity=[
            SeverityCount(severity=severity, count=by_severity.get(severity, 0))
            for severity in get_args(IssueSeverity)
        ],
        projects=[
            ProjectProgress(
                id=project.id,
                name=project.name,
                total_tasks=task_counts.get(project.id, (0, 0))[0],
                completed_tasks=task_counts.get(project.id, (0, 0))[1],
            )
            for project in projects
        ],
        # Busiest first.
        workload=sorted(workload, key=lambda person: -person.open_tasks),
    )


def get_employee_dashboard(db: Session, user: Employee, today: date) -> EmployeeDashboard:
    """Only the user's own tasks, assigned issues and notifications."""
    tasks = (
        _tasks(db)
        .options(joinedload(Task.project), joinedload(Task.assignee))
        .filter(Task.assignee_id == user.id)
        .order_by(Task.due_date, Task.id)
        .all()
    )
    with_deadline = [
        DashboardTask(**TaskRead.model_validate(task).model_dump(), project_name=task.project.name)
        for task in tasks
        if task.due_date is not None and task.status != "Completed"
    ]
    last_soon_day = today + timedelta(days=DUE_SOON_DAYS)
    issues = _open_issues(db).filter(Issue.assignee_id == user.id).order_by(Issue.id.desc()).all()

    return EmployeeDashboard(
        active_projects=len({task.project_id for task in tasks}),
        total_tasks=len(tasks),
        completed_tasks=sum(task.status == "Completed" for task in tasks),
        tasks_by_status=_count_statuses(Counter(task.status for task in tasks)),
        overdue_tasks=[task for task in with_deadline if task.due_date < today],
        due_soon_tasks=[task for task in with_deadline if today <= task.due_date <= last_soon_day],
        assigned_issues=[
            DashboardIssue(id=issue.id, title=issue.title, severity=issue.severity, status=issue.status)
            for issue in issues
        ],
        recent_notifications=list_notifications(db, user.id)[:RECENT_NOTIFICATIONS],
    )
