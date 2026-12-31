from pydantic import BaseModel

from app.schemas.issue import IssueSeverity, IssueStatus
from app.schemas.notification import NotificationRead
from app.schemas.task import TaskRead, TaskStatus


class StatusCount(BaseModel):
    status: TaskStatus
    count: int


class SeverityCount(BaseModel):
    severity: IssueSeverity
    count: int


class ProjectProgress(BaseModel):
    id: int
    name: str
    total_tasks: int
    completed_tasks: int


class PersonWorkload(BaseModel):
    id: int
    name: str
    open_tasks: int


class AdminDashboard(BaseModel):
    active_projects: int
    total_tasks: int
    overdue_tasks: int
    open_issues: int
    tasks_by_status: list[StatusCount]
    open_issues_by_severity: list[SeverityCount]
    projects: list[ProjectProgress]
    workload: list[PersonWorkload]


class DashboardTask(TaskRead):
    project_name: str


class DashboardIssue(BaseModel):
    """No project name, because the assignee may be from outside the project."""

    id: int
    title: str
    severity: IssueSeverity
    status: IssueStatus


class EmployeeDashboard(BaseModel):
    active_projects: int
    total_tasks: int
    completed_tasks: int
    tasks_by_status: list[StatusCount]
    overdue_tasks: list[DashboardTask]
    due_soon_tasks: list[DashboardTask]
    assigned_issues: list[DashboardIssue]
    recent_notifications: list[NotificationRead]
