from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.services import ConflictError
from app.services.employee_service import create_employee, list_employees, update_employee
from app.security import require_admin


router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeRead])
def get_employees(db: Session = Depends(get_db), _admin=Depends(require_admin)):
    return list_employees(db)


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def add_employee(data: EmployeeCreate, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    try:
        return create_employee(db, data)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.patch("/{employee_id}", response_model=EmployeeRead)
def edit_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    try:
        return update_employee(db, employee_id, data)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
