from collections.abc import Generator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, utc_now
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
    assert [project["name"] for project in client.get("/projects").json()] == ["Assigned project"]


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


def test_name_and_designation_are_required(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    account = {"name": "No Title", "email": "no-title@test.local", "password": "NoTitle123!"}
    assert client.post("/employees", json=account).status_code == 422
    assert client.post("/employees", json={**account, "designation": "  "}).status_code == 422
    assert client.patch("/employees/3", json={"designation": None}).status_code == 422
    assert client.patch("/employees/3", json={"name": "  "}).status_code == 422
    assert client.patch("/employees/3", json={"department": "Sales"}).status_code == 200

    assert client.patch("/auth/me", json={"name": "Admin User"}).status_code == 422
    assert client.patch("/auth/me", json={"name": "Admin User", "designation": " "}).status_code == 422
    assert client.patch("/auth/me", json={"name": " ", "designation": "Manager"}).status_code == 422
    updated = client.patch("/auth/me", json={"name": "Admin User", "designation": " Manager "})
    assert updated.status_code == 200
    assert updated.json()["designation"] == "Manager"


def test_admin_must_set_passwords_of_at_least_8_characters(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    account = {"name": "Short", "email": "short@test.local", "designation": "Tester"}
    assert client.post("/employees", json={**account, "password": "1234567"}).status_code == 422
    created = client.post("/employees", json={**account, "password": "12345678"})
    assert created.status_code == 201
    employee_url = f"/employees/{created.json()['id']}"
    assert client.patch(employee_url, json={"password": "1234567"}).status_code == 422
    assert client.patch(employee_url, json={"password": "87654321"}).status_code == 200
    login(client, "short@test.local", "87654321")


def test_change_password_replaces_password_and_ends_other_sessions(client: TestClient):
    old, new = "OldPass123!", "NewPass456!"
    email = "password@test.local"

    def change(current: str, replacement: str) -> int:
        return client.post("/auth/change-password", json={
            "current_password": current,
            "new_password": replacement,
        }).status_code

    assert change(old, new) == 401
    login(client, "admin@test.local", "AdminPass123!")
    assert client.post("/employees", json={
        "name": "Password User", "email": email, "password": old, "designation": "Tester",
    }).status_code == 201

    with TestClient(app) as other_browser, TestClient(app) as other_user:
        login(other_browser, email, old)
        login(other_user, "employee@test.local", "EmployeePass123!")
        login(client, email, old)

        assert change("wrong password", new) == 400
        assert change(old, "short12") == 422
        assert change(old, old) == 400
        assert other_browser.get("/auth/me").status_code == 200

        assert change(old, new) == 204
        assert client.get("/auth/me").status_code == 200
        assert other_browser.get("/auth/me").status_code == 401
        assert other_browser.post("/auth/refresh").status_code == 401
        assert other_user.get("/auth/me").status_code == 200

    assert client.post("/auth/login", json={"email": email, "password": old}).status_code == 401
    login(client, email, new)


def test_archived_project_is_read_only_until_restored(client: TestClient):
    login(client, "admin@test.local", "AdminPass123!")
    project_id = client.post("/projects", json={"name": "Archive me"}).json()["id"]
    project_url = f"/projects/{project_id}"
    task = client.post(f"{project_url}/tasks", json={
        "title": "Kept task", "assignee_id": 2, "due_date": "2030-01-15",
    }).json()
    task_url = f"/tasks/{task['id']}"
    calendar_url = "/tasks/calendar?from=2030-01-01&to=2030-01-31"
    assert len(client.get(calendar_url).json()) == 1

    archived = client.post(f"{project_url}/archive")
    assert archived.status_code == 200
    assert archived.json()["archived_at"] is not None
    assert archived.json()["archived_by_name"] == "Admin User"
    assert client.post(f"{project_url}/archive").status_code == 409

    # It moves from the active list to the archived list.
    assert project_id not in [item["id"] for item in client.get("/projects").json()]
    assert [item["id"] for item in client.get("/projects?archived=true").json()] == [project_id]
    assert client.get(calendar_url).json() == []

    # Everything can be viewed, but nothing can be changed.
    assert client.get(project_url).json()["tasks"][0]["title"] == "Kept task"
    assert client.get(f"{task_url}/activity").status_code == 200
    assert client.post(f"{project_url}/tasks", json={"title": "New"}).status_code == 409
    assert client.patch(task_url, json={"status": "Completed"}).status_code == 409
    assert client.delete(task_url).status_code == 409
    assert client.patch(project_url, json={"name": "Renamed"}).status_code == 409
    assert client.delete(project_url).status_code == 409

    login(client, "employee@test.local", "EmployeePass123!")
    assert client.get(project_url).json()["archived_by_name"] == "Admin User"
    assert client.patch(task_url, json={"status": "Completed"}).status_code == 409

    login(client, "admin@test.local", "AdminPass123!")
    restored = client.post(f"{project_url}/restore")
    assert restored.status_code == 200
    assert restored.json()["archived_at"] is None
    assert restored.json()["archived_by_name"] is None
    assert client.post(f"{project_url}/restore").status_code == 409
    assert client.get(f"{project_url}/tasks").json() == [task]
    assert client.patch(task_url, json={"status": "Completed"}).status_code == 200


def test_only_admins_archive_and_employees_see_only_their_archived_projects(client: TestClient):
    login(client, "employee@test.local", "EmployeePass123!")
    assert client.post("/projects/1/archive").status_code == 403
    login(client, "admin@test.local", "AdminPass123!")
    assert client.post("/projects/1/archive").status_code == 200
    assert client.post("/projects/2/archive").status_code == 200
    assert client.post("/projects/999/archive").status_code == 404

    login(client, "employee@test.local", "EmployeePass123!")
    assert [item["id"] for item in client.get("/projects?archived=true").json()] == [1]
    assert client.get("/projects/2").status_code == 403
    assert client.post("/projects/1/restore").status_code == 403


def make_board(client: TestClient, name: str, *tasks: tuple[str, int]) -> tuple[int, dict[str, int]]:
    """Create a project with (title, assignee id) tasks. Returns its id and the task ids."""
    login(client, "admin@test.local", "AdminPass123!")
    project_id = client.post("/projects", json={"name": name}).json()["id"]
    ids = {}
    for title, assignee_id in tasks:
        created = client.post(f"/projects/{project_id}/tasks", json={"title": title, "assignee_id": assignee_id})
        ids[title] = created.json()["id"]
    return project_id, ids


def column(client: TestClient, project_id: int, status: str) -> list[str]:
    tasks = client.get(f"/projects/{project_id}/tasks", params={"status": status}).json()
    return [task["title"] for task in sorted(tasks, key=lambda task: task["position"])]


def test_move_saves_status_and_order(client: TestClient):
    project_id, ids = make_board(client, "Board", ("A", 2), ("B", 2), ("C", 2))
    assert column(client, project_id, "Todo") == ["A", "B", "C"]

    def move(title: str, status: str, before: str | None = None):
        return client.post(f"/tasks/{ids[title]}/move", json={"status": status, "before_id": ids.get(before)})

    b_updated_at = client.get(f"/tasks/{ids['B']}").json()["updated_at"]
    assert move("C", "Todo", before="A").status_code == 200
    assert column(client, project_id, "Todo") == ["C", "A", "B"]
    assert client.get(f"/tasks/{ids['B']}").json()["updated_at"] == b_updated_at

    moved = move("A", "Review")
    assert (moved.json()["status"], moved.json()["position"]) == ("Review", 0)
    assert move("B", "Review", before="A").status_code == 200
    assert column(client, project_id, "Review") == ["B", "A"]
    activity = client.get(f"/tasks/{ids['A']}/activity").json()
    assert activity[0]["details"] == "Status changed from Todo to Review"

    # A card outside the target column cannot be used as the place to drop.
    assert move("B", "Review", before="C").status_code == 409
    assert move("B", "Blocked").status_code == 422
    assert client.post("/tasks/9999/move", json={"status": "Todo"}).status_code == 404

    # Changing the status in a form puts the task at the end of the new column.
    assert client.patch(f"/tasks/{ids['C']}", json={"status": "Review"}).status_code == 200
    assert column(client, project_id, "Review") == ["B", "A", "C"]


def test_employee_moves_only_own_tasks_and_hidden_cards_keep_their_order(client: TestClient):
    project_id, ids = make_board(client, "Shared board", ("Mine 1", 2), ("Hidden 1", 3), ("Mine 2", 2), ("Hidden 2", 3))
    url = f"/tasks/{ids['Mine 2']}/move"

    login(client, "employee@test.local", "EmployeePass123!")
    assert client.post(f"/tasks/{ids['Hidden 1']}/move", json={"status": "Review"}).status_code == 403
    # This employee sees only their own two cards, and swaps them.
    assert client.post(url, json={"status": "Todo", "before_id": ids["Mine 1"]}).status_code == 200

    login(client, "admin@test.local", "AdminPass123!")
    assert column(client, project_id, "Todo") == ["Mine 2", "Mine 1", "Hidden 1", "Hidden 2"]

    client.post(f"/projects/{project_id}/archive")
    assert client.post(url, json={"status": "Completed"}).status_code == 409
    login(client, "employee@test.local", "EmployeePass123!")
    assert client.post(url, json={"status": "Completed"}).status_code == 409
    client.cookies.clear()
    assert client.post(url, json={"status": "Completed"}).status_code == 401


def test_review_counts_priority_filter_and_project_progress(client: TestClient):
    project_id, ids = make_board(client, "Progress", ("One", 2), ("Two", 2), ("Three", 3))
    before = client.get("/dashboard").json()["review_tasks"]
    client.patch(f"/tasks/{ids['One']}", json={"status": "Completed", "priority": "High"})
    client.patch(f"/tasks/{ids['Three']}", json={"status": "Review"})
    assert client.get("/dashboard").json()["review_tasks"] == before + 1

    high = client.get(f"/projects/{project_id}/tasks?priority=High").json()
    assert [task["title"] for task in high] == ["One"]
    assert client.get(f"/projects/{project_id}/tasks?priority=Urgent").status_code == 422

    def progress() -> tuple[int, int]:
        project = next(item for item in client.get("/projects").json() if item["id"] == project_id)
        return project["completed_tasks"], project["total_tasks"]

    assert progress() == (1, 3)
    login(client, "employee@test.local", "EmployeePass123!")
    assert progress() == (1, 2)


EMPLOYEE = ("employee@test.local", "EmployeePass123!")
OTHER = ("other@test.local", "EmployeePass123!")
ADMIN = ("admin@test.local", "AdminPass123!")


def new_messages(client: TestClient, account: tuple[str, str]) -> list[str]:
    """Log in, return the unread messages (oldest first) and mark them as read."""
    login(client, *account)
    items = client.get("/notifications").json()
    messages = [item["message"] for item in reversed(items) if item["read_at"] is None]
    assert client.get("/notifications/unread-count").json() == {"unread": len(messages)}
    assert client.post("/notifications/read-all").status_code == 204
    assert client.get("/notifications/unread-count").json() == {"unread": 0}
    return messages


def test_task_changes_notify_the_right_people(client: TestClient):
    login(client, *ADMIN)
    second_admin = ("second-admin@test.local", "SecondAdmin123!")
    created = client.post("/employees", json={
        "name": "Second Admin", "email": second_admin[0], "password": second_admin[1],
        "designation": "Manager", "role": "admin",
    })
    everyone = (EMPLOYEE, OTHER, ADMIN, second_admin)
    for account in everyone:
        new_messages(client, account)

    # Creating an assigned task and reassigning it notify only the new assignee.
    project_id, ids = make_board(client, "Notify", ("Task", 2))
    task_url = f"/tasks/{ids['Task']}"
    client.patch(task_url, json={"assignee_id": 3})
    client.patch(task_url, json={"assignee_id": 3, "title": "Task"})
    assert new_messages(client, EMPLOYEE) == ['Admin User assigned you to "Task" in Notify']
    assert new_messages(client, second_admin) == []

    # Both ways to change a status notify the admins, but not the person who did it.
    login(client, *OTHER)
    client.patch(task_url, json={"status": "In Progress"})
    client.post(f"{task_url}/move", json={"status": "Review"})
    # The status stays the same here, so nothing is sent.
    client.patch(task_url, json={"status": "Review"})
    client.post(f"{task_url}/move", json={"status": "Review"})
    expected = [
        'Employee Two moved "Task" from To Do to In Progress',
        'Employee Two moved "Task" from In Progress to Review',
    ]
    assert new_messages(client, ADMIN) == expected
    assert new_messages(client, second_admin) == expected
    assert new_messages(client, OTHER) == ['Admin User assigned you to "Task" in Notify']

    # The assignee is told when an admin changes the status. Deactivated users are not.
    login(client, *ADMIN)
    admin_url = f"/employees/{created.json()['id']}"
    client.patch(admin_url, json={"is_active": False})
    client.post(f"{task_url}/move", json={"status": "Completed"})
    client.patch(admin_url, json={"is_active": True})
    assert new_messages(client, second_admin) == []
    assert new_messages(client, ADMIN) == []
    assert new_messages(client, OTHER) == ['Admin User moved "Task" from Review to Completed']
    assert client.get("/notifications").json()[0]["link"] == f"#/projects/{project_id}"

    # A refused change sends nothing.
    login(client, *ADMIN)
    client.post(f"/projects/{project_id}/archive")
    assert client.post(f"{task_url}/move", json={"status": "Todo"}).status_code == 409
    assert new_messages(client, OTHER) == []


def test_notifications_are_private(client: TestClient):
    assert client.get("/notifications").status_code == 401
    make_board(client, "Private", ("Secret", 2))
    login(client, *EMPLOYEE)
    item = client.get("/notifications").json()[0]
    url = f"/notifications/{item['id']}/read"

    for account in (OTHER, ADMIN):
        login(client, *account)
        assert item["id"] not in [row["id"] for row in client.get("/notifications").json()]
        assert client.post(url).status_code == 403
        assert client.post("/notifications/read-all").status_code == 204

    login(client, *EMPLOYEE)
    assert client.get("/notifications").json()[0]["read_at"] is None
    read = client.post(url)
    assert read.status_code == 200
    assert read.json()["read_at"] is not None
    assert client.post(url).json() == read.json()
    assert client.post("/notifications/99999/read").status_code == 404

    older = client.get(f"/notifications?before_id={item['id']}").json()
    assert all(row["id"] < item["id"] for row in older)


def test_due_date_cannot_be_set_before_today(client: TestClient, database):
    project_id, ids = make_board(client, "Due dates", ("Late", 2))
    tasks_url, task_url = f"/projects/{project_id}/tasks", f"/tasks/{ids['Late']}"
    today = utc_now().date()
    yesterday = str(today - timedelta(days=1))

    refused = client.post(tasks_url, json={"title": "Past", "due_date": yesterday})
    assert refused.status_code == 422
    assert "cannot be before today" in refused.json()["detail"]
    assert client.post(tasks_url, json={"title": "Today", "due_date": str(today)}).status_code == 201
    assert client.patch(task_url, json={"due_date": yesterday}).status_code == 422
    assert client.patch(task_url, json={"due_date": str(today)}).status_code == 200

    # Make the task overdue. It can still be edited, moved and completed.
    db = database()
    db.query(Task).filter(Task.id == ids["Late"]).update({"due_date": today - timedelta(days=1)})
    db.commit()
    db.close()
    assert client.patch(task_url, json={"title": "Renamed", "due_date": yesterday}).status_code == 200
    assert client.patch(task_url, json={"due_date": str(today - timedelta(days=2))}).status_code == 422
    login(client, *EMPLOYEE)
    assert client.post(f"{task_url}/move", json={"status": "Review"}).status_code == 200
    assert client.patch(task_url, json={"status": "Completed"}).status_code == 200
    login(client, *ADMIN)
    assert client.patch(task_url, json={"due_date": None}).status_code == 200
