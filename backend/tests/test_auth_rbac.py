from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Employee, Project, Task
from app.schemas.employee import EmployeeCreate
from app.security import hash_password
from app.services.employee_service import seed_employees


@pytest.fixture(scope="module")
def database() -> Generator[sessionmaker, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = TestingSession()
    admin = Employee(
        name="Admin User",
        email="admin@test.local",
        password_hash=hash_password("AdminPass123!"),
        role="admin",
        is_active=True,
    )
    employee = Employee(
        name="Employee One",
        email="employee@test.local",
        password_hash=hash_password("EmployeePass123!"),
        role="employee",
        is_active=True,
    )
    other = Employee(
        name="Employee Two",
        email="other@test.local",
        password_hash=hash_password("EmployeePass123!"),
        role="employee",
        is_active=True,
    )
    db.add_all([admin, employee, other])
    db.flush()
    assigned_project = Project(name="Assigned project")
    private_project = Project(name="Other project")
    db.add_all([assigned_project, private_project])
    db.flush()
    db.add_all([
        Task(project_id=assigned_project.id, assignee_id=employee.id, title="Employee task", status="Todo", priority="Medium"),
        Task(project_id=private_project.id, assignee_id=other.id, title="Other task", status="Todo", priority="High"),
    ])
    db.commit()
    db.close()
    yield TestingSession
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(database) -> Generator[TestClient, None, None]:
    def override_get_db():
        db = database()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def login(client: TestClient, email: str, password: str) -> dict:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["user"]


def test_login_roles_and_invalid_credentials(client: TestClient):
    assert login(client, "admin@test.local", "AdminPass123!")["role"] == "admin"
    assert login(client, "employee@test.local", "EmployeePass123!")["role"] == "employee"
    assert client.post("/auth/login", json={"email": "admin@test.local", "password": "wrong"}).status_code == 401


def test_protected_endpoints_require_a_session(client: TestClient):
    assert client.get("/projects").status_code == 401
    assert client.get("/dashboard").status_code == 401


def test_admin_can_create_employee_and_manage_projects(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    created = client.post("/employees", json={
        "name": "New Teammate",
        "email": "new@test.local",
        "password": "NewEmployee123!",
        "designation": "Tester",
    })
    assert created.status_code == 201
    assert created.json()["role"] == "employee"
    assert "password_hash" not in created.json()
    project = client.post("/projects", json={"name": "Admin project"})
    assert project.status_code == 201


def test_admin_can_create_admin_and_created_admin_can_login(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    created = client.post("/employees", json={
        "name": "Created Admin",
        "email": "created-admin@test.local",
        "password": "CreatedAdmin123!",
        "designation": "Administrator",
        "role": "admin",
    })
    assert created.status_code == 201
    assert created.json()["role"] == "admin"
    logged_in = client.post("/auth/login", json={
        "email": "created-admin@test.local",
        "password": "CreatedAdmin123!",
    })
    assert logged_in.status_code == 200
    assert logged_in.json()["user"]["role"] == "admin"
    assert client.get("/auth/me").json()["email"] == "created-admin@test.local"


def test_public_registration_is_removed(client: TestClient):
    response = client.post("/auth/register", json={
        "name": "Public User",
        "email": "public@test.local",
        "password": "PublicPass123!",
        "role": "employee",
    })
    assert response.status_code == 404


def test_employee_cannot_use_admin_employee_or_project_apis(client: TestClient):
    login(client, "employee@test.local", "EmployeePass123!")
    assert client.get("/employees").status_code == 403
    assert client.post("/employees", json={
        "name": "Escalation",
        "email": "escalate@test.local",
        "password": "EmployeePass123!",
    }).status_code == 403
    assert client.post("/projects", json={"name": "Nope"}).status_code == 403
    assert client.get("/projects").json() == [
        {"id": 1, "name": "Assigned project", "description": None, "created_at": client.get("/projects").json()[0]["created_at"]}
    ]


def test_employee_can_update_only_own_task_status(client: TestClient):
    login(client, "employee@test.local", "EmployeePass123!")
    assert client.patch("/tasks/1", json={"status": "In Progress"}).status_code == 200
    assert client.patch("/tasks/1", json={"assignee_id": 2}).status_code == 403
    assert client.get("/tasks/2").status_code == 403
    assert client.delete("/tasks/1").status_code == 403


def test_employee_project_task_and_dashboard_data_are_scoped(client: TestClient):
    login(client, "employee@test.local", "EmployeePass123!")
    projects = client.get("/projects").json()
    assert [project["name"] for project in projects] == ["Assigned project"]
    assert client.get("/projects/2").status_code == 403
    assert [task["title"] for task in client.get("/projects/1/tasks").json()] == ["Employee task"]
    dashboard = client.get("/dashboard").json()
    assert dashboard["total_tasks"] == 1
    assert len(dashboard["tasks_per_employee"]) == 1


def test_switch_user_replaces_session_and_logout_revokes_it(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    admin_session = client.cookies.get("taskflow_access")
    switched = client.post("/auth/switch-user", json={
        "email": "employee@test.local",
        "password": "EmployeePass123!",
    })
    assert switched.status_code == 200
    assert switched.json()["user"]["role"] == "employee"
    assert client.cookies.get("taskflow_access") != admin_session
    assert client.get("/auth/me").json()["role"] == "employee"
    assert client.get("/employees").status_code == 403
    assert client.post("/auth/logout").status_code == 204
    assert client.get("/projects").status_code == 401


def test_bad_switch_credentials_leave_current_session_active(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    response = client.post("/auth/switch-user", json={
        "email": "employee@test.local",
        "password": "bad password",
    })
    assert response.status_code == 401
    assert client.get("/auth/me").json()["role"] == "admin"


def test_refresh_restores_session_after_access_cookie_expires(client: TestClient):
    response = client.post("/auth/login", json={
        "email": "employee@test.local",
        "password": "EmployeePass123!",
        "remember_me": True,
    })
    assert response.status_code == 200
    # The browser drops the access cookie after 15 minutes.
    client.cookies.delete("taskflow_access")
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/refresh").status_code == 200
    assert client.get("/auth/me").json()["email"] == "employee@test.local"


def test_tasks_include_assignee_name(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    created = client.post("/projects/1/tasks", json={"title": "Unassigned task"})
    assert created.status_code == 201
    assert created.json()["assignee_name"] is None
    task_id = created.json()["id"]
    updated = client.patch(f"/tasks/{task_id}", json={"assignee_id": 3})
    assert updated.json()["assignee_name"] == "Employee Two"
    names = {task["title"]: task["assignee_name"] for task in client.get("/projects/1/tasks").json()}
    assert names == {"Employee task": "Employee One", "Unassigned task": "Employee Two"}


def test_seed_saves_and_keeps_department_and_designation(database):
    demo = EmployeeCreate(
        name="Demo User",
        email="demo@test.local",
        password="DemoPass123!",
        department="Design",
        designation="Product Designer",
    )
    db = database()
    try:
        assert seed_employees(db, [demo]) == 1
        user = db.query(Employee).filter(Employee.email == "demo@test.local").one()
        assert (user.department, user.designation) == ("Design", "Product Designer")

        # Seeding again fills in missing details but keeps changed ones.
        user.department = None
        user.designation = "Lead Designer"
        db.commit()
        assert seed_employees(db, [demo]) == 0
        assert (user.department, user.designation) == ("Design", "Lead Designer")
    finally:
        db.close()
