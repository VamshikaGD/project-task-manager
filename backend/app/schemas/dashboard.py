from pydantic import BaseModel


class EmployeeTaskCount(BaseModel):
    employee_id: int
    employee_name: str
    task_count: int
    open_tasks: int = 0
    completed_tasks: int = 0
    overdue_tasks: int = 0


class DashboardRead(BaseModel):
    total_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    review_tasks: int
    tasks_per_employee: list[EmployeeTaskCount]
