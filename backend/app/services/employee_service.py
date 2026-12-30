from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Employee
from app.schemas.employee import EmployeeCreate
from app.schemas.employee import EmployeeUpdate
from app.security import hash_password, verify_password
from app.services.errors import ConflictError


def list_employees(db: Session) -> list[Employee]:
    return db.query(Employee).order_by(Employee.name.asc()).all()


def create_employee(db: Session, data: EmployeeCreate) -> Employee:
    existing = db.query(Employee).filter(Employee.email == data.email).first()
    if existing:
        raise ConflictError("An employee with this email already exists")

    employee = Employee(
        name=data.name,
        email=str(data.email).lower(),
        password_hash=hash_password(data.password),
        role=data.role,
        department=data.department,
        designation=data.designation,
    )
    db.add(employee)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("An employee with this email already exists") from error
    db.refresh(employee)
    return employee


def update_employee(db: Session, employee_id: int, data: EmployeeUpdate) -> Employee:
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if employee is None:
        raise LookupError("Employee was not found")
    values = data.model_dump(exclude_unset=True)
    if "email" in values and values["email"] is not None:
        values["email"] = str(values["email"]).lower()
        duplicate = db.query(Employee).filter(
            Employee.email == values["email"], Employee.id != employee_id
        ).first()
        if duplicate:
            raise ConflictError("An employee with this email already exists")
    password = values.pop("password", None)
    if password:
        employee.password_hash = hash_password(password)
    for field, value in values.items():
        setattr(employee, field, value)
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
        existing = db.query(Employee).filter(Employee.email == str(data.email)).first()
        if existing:
            existing.role = "employee"
            existing.is_active = True
            if not verify_password(data.password, existing.password_hash):
                existing.password_hash = hash_password(data.password)
            # Fill in missing details, but keep any the user has changed.
            existing.department = existing.department or data.department
            existing.designation = existing.designation or data.designation
            continue
        db.add(Employee(
            name=data.name,
            email=str(data.email),
            password_hash=hash_password(data.password),
            role="employee",
            department=data.department,
            designation=data.designation,
        ))
        created_count += 1
    db.commit()
    return created_count
