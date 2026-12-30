from datetime import date

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import Employee, Project, Task
from app.schemas.dashboard import DashboardRead, EmployeeTaskCount


def get_dashboard(db: Session, employee_id: int | None = None) -> DashboardRead:
    if employee_id is None:
        total_projects = db.query(func.count(Project.id)).scalar() or 0
        total_tasks = db.query(func.count(Task.id)).scalar() or 0
        status_query = db.query(Task.status, func.count(Task.id)).group_by(Task.status)
    else:
        total_projects = (
            db.query(func.count(func.distinct(Task.project_id)))
            .filter(Task.assignee_id == employee_id)
            .scalar() or 0
        )
        total_tasks = db.query(func.count(Task.id)).filter(Task.assignee_id == employee_id).scalar() or 0
        status_query = (
            db.query(Task.status, func.count(Task.id))
            .filter(Task.assignee_id == employee_id)
            .group_by(Task.status)
        )

    status_counts = dict(status_query.all())

    employee_counts = (
        db.query(
            Employee.id,
            Employee.name,
            func.count(Task.id).label("task_count"),
            func.sum(case((Task.status != "Completed", 1), else_=0)).label("open_tasks"),
            func.sum(case((Task.status == "Completed", 1), else_=0)).label("completed_tasks"),
            func.sum(
                case(
                    (
                        (Task.due_date < date.today()) & (Task.status != "Completed"),
                        1,
                    ),
                    else_=0,
                )
            ).label("overdue_tasks"),
        )
        .outerjoin(Task, Task.assignee_id == Employee.id)
        .filter(Employee.id == employee_id if employee_id is not None else True)
        .group_by(Employee.id, Employee.name)
        .order_by(Employee.name.asc())
        .all()
    )

    return DashboardRead(
        total_projects=total_projects,
        total_tasks=total_tasks,
        completed_tasks=status_counts.get("Completed", 0),
        pending_tasks=status_counts.get("Todo", 0),
        in_progress_tasks=status_counts.get("In Progress", 0),
        review_tasks=status_counts.get("Review", 0),
        tasks_per_employee=[
            EmployeeTaskCount(
                employee_id=employee_id,
                employee_name=name,
                task_count=task_count,
                open_tasks=open_tasks or 0,
                completed_tasks=completed_tasks or 0,
                overdue_tasks=overdue_tasks or 0,
            )
            for (
                employee_id,
                name,
                task_count,
                open_tasks,
                completed_tasks,
                overdue_tasks,
            ) in employee_counts
        ],
    )
