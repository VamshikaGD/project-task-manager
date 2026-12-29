from app.database import Base, SessionLocal, engine, upgrade_schema
from app.models import Employee as Employee
from app.models import Project as Project
from app.models import Task as Task
from app.schemas.employee import EmployeeCreate
from app.security import hash_password, verify_password
from app.services.employee_service import seed_employees


SEED_EMPLOYEES = [
    EmployeeCreate(name="Asha Rao", email="asha@example.com", password="EmployeePass123!", department="Design", designation="Product Designer"),
    EmployeeCreate(name="Ben Smith", email="ben@example.com", password="EmployeePass123!", department="Engineering", designation="Frontend Engineer"),
    EmployeeCreate(name="Chloe Lee", email="chloe@example.com", password="EmployeePass123!", department="Product", designation="Product Manager"),
    EmployeeCreate(name="Ravi Kumar", email="ravi@example.com", password="EmployeePass123!", department="Engineering", designation="Backend Engineer"),
    EmployeeCreate(name="Maya Patel", email="maya@example.com", password="EmployeePass123!", department="Marketing", designation="Marketing Specialist"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    upgrade_schema()
    db = SessionLocal()
    try:
        admin = db.query(Employee).filter(Employee.email == "admin@taskflow.local").first()
        if not admin:
            db.add(Employee(
                name="TaskFlow Admin",
                email="admin@taskflow.local",
                password_hash=hash_password("AdminPass123!"),
                role="admin",
                department="Operations",
                designation="Administrator",
                is_active=True,
            ))
            db.commit()
        else:
            admin.role = "admin"
            admin.is_active = True
            if not verify_password("AdminPass123!", admin.password_hash):
                admin.password_hash = hash_password("AdminPass123!")
            db.commit()
        created_count = seed_employees(db, SEED_EMPLOYEES)
        print(f"Seeded {created_count} employee(s) and ensured the demo admin account exists.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
