from app.database import Base, SessionLocal, engine
from app.models import Employee as Employee
from app.models import Project as Project
from app.models import Task as Task
from app.schemas.employee import EmployeeCreate
from app.services.employee_service import seed_employees


SEED_EMPLOYEES = [
    EmployeeCreate(name="Asha Rao", email="asha@example.com"),
    EmployeeCreate(name="Ben Smith", email="ben@example.com"),
    EmployeeCreate(name="Chloe Lee", email="chloe@example.com"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        created_count = seed_employees(db, SEED_EMPLOYEES)
        print(f"Seeded {created_count} employee(s).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
