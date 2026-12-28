from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Employee
from app.schemas.employee import EmployeeCreate
from app.services.errors import ConflictError


def list_employees(db: Session) -> list[Employee]:
    return db.query(Employee).order_by(Employee.name.asc()).all()


def create_employee(db: Session, data: EmployeeCreate) -> Employee:
    existing = db.query(Employee).filter(Employee.email == data.email).first()
    if existing:
        raise ConflictError("An employee with this email already exists")

    employee = Employee(name=data.name, email=str(data.email))
    db.add(employee)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("An employee with this email already exists") from error
    db.refresh(employee)
    return employee


def seed_employees(db: Session, employees: list[EmployeeCreate]) -> int:
    created_count = 0
    for data in employees:
        if db.query(Employee).filter(Employee.email == str(data.email)).first():
            continue
        db.add(Employee(name=data.name, email=str(data.email)))
        created_count += 1
    db.commit()
    return created_count
