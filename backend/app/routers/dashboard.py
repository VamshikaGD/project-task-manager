from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db, utc_now
from app.schemas.dashboard import AdminDashboard, EmployeeDashboard
from app.services.dashboard_service import get_admin_dashboard, get_employee_dashboard
from app.models import Employee
from app.security import get_current_user


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=AdminDashboard | EmployeeDashboard)
def dashboard(
    today: date | None = None,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    # The browser sends its local date, so the numbers match the Overdue labels on tasks.
    today = today or utc_now().date()
    if user.role == "admin":
        return get_admin_dashboard(db, today)
    return get_employee_dashboard(db, user, today)
