from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.dashboard import DashboardRead
from app.services.dashboard_service import get_dashboard
from app.models import Employee
from app.security import get_current_user


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardRead)
def dashboard(db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    return get_dashboard(db, None if user.role == "admin" else user.id)
