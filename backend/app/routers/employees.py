from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.employee import EmployeeCreate, EmployeeRead
from app.services import ConflictError
from app.services.employee_service import create_employee, list_employees


router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeRead])
def get_employees(db: Session = Depends(get_db)):
    return list_employees(db)


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def add_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    try:
        return create_employee(db, data)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
