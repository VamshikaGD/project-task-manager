from collections.abc import Generator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, utc_now
from app import storage
from app.main import app
from app.models import Employee, IssueActivity, IssueComment, Project, Task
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


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    """Keep test files out of the real backend/storage folder."""
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path / "storage")
    return tmp_path / "storage"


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
    assert "workload" not in dashboard
    assert "projects" not in dashboard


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

    def in_review() -> int:
        rows = client.get("/dashboard").json()["tasks_by_status"]
        return next(row["count"] for row in rows if row["status"] == "Review")

    before = in_review()
    client.patch(f"/tasks/{ids['One']}", json={"status": "Completed", "priority": "High"})
    client.patch(f"/tasks/{ids['Three']}", json={"status": "Review"})
    assert in_review() == before + 1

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


def raise_issue(client: TestClient, project_id: int, account: tuple[str, str], **fields) -> dict:
    login(client, *account)
    created = client.post(f"/projects/{project_id}/issues", json={"title": "Bug", **fields})
    assert created.status_code == 201, created.json()
    return created.json()


def add_outsider(client: TestClient, email: str) -> tuple[int, tuple[str, str]]:
    """Create an employee who is not in any project."""
    login(client, *ADMIN)
    created = client.post("/employees", json={
        "name": "Out Sider", "email": email, "password": "Outsider123!", "designation": "Tester",
    })
    return created.json()["id"], (email, "Outsider123!")


def test_issue_goes_through_every_status_and_back_to_open(client: TestClient):
    project_id, ids = make_board(client, "Issue life", ("Mine", 2), ("Theirs", 3))
    issue = raise_issue(client, project_id, EMPLOYEE, severity="Critical", task_id=ids["Mine"])
    assert (issue["status"], issue["severity"], issue["reporter_name"]) == ("Open", "Critical", "Employee One")
    url = f"/issues/{issue['id']}"

    # The reporter cannot assign it or change its status, and an open issue cannot be reopened.
    assert client.patch(url, json={"assignee_id": 2}).status_code == 403
    assert client.patch(url, json={"status": "Resolved"}).status_code == 403
    assert client.post(f"{url}/reopen").status_code == 409

    login(client, *ADMIN)
    assert client.patch(url, json={"assignee_id": 3}).json()["assignee_name"] == "Employee Two"
    login(client, *OTHER)
    assert client.patch(url, json={"assignee_id": None}).status_code == 403
    for status in ("In Progress", "Resolved", "Closed"):
        assert client.patch(url, json={"status": status}).json()["status"] == status
    client.patch(url, json={"status": "Closed"})
    assert client.patch(url, json={"status": "Blocked"}).status_code == 422
    assert client.patch(url, json={"status": None}).status_code == 422

    # The reporter can reopen it.
    login(client, *EMPLOYEE)
    reopened = client.post(f"{url}/reopen")
    assert reopened.status_code == 200
    assert [item["details"] for item in reversed(reopened.json()["activities"])] == [
        "Issue raised",
        "Assignee changed from Unassigned to Employee Two",
        "Status changed from Open to In Progress",
        "Status changed from In Progress to Resolved",
        "Status changed from Resolved to Closed",
        "Status changed from Closed to Open",
    ]
    assert reopened.json()["activities"][0]["actor_name"] == "Employee One"

    # Another member who is not the reporter or assignee cannot reopen it.
    login(client, *ADMIN)
    client.patch(url, json={"status": "Closed", "assignee_id": None})
    login(client, *OTHER)
    assert client.post(f"{url}/reopen").status_code == 403


def test_only_project_members_can_use_issues(client: TestClient):
    project_id, ids = make_board(client, "Members", ("Mine", 2), ("Theirs", 3))
    issues_url = f"/projects/{project_id}/issues"
    issue = raise_issue(client, project_id, EMPLOYEE, task_id=ids["Mine"])
    url = f"/issues/{issue['id']}"
    _, outsider = add_outsider(client, "issue-outsider@test.local")

    login(client, *outsider)
    assert client.get(f"/projects/{project_id}/members").status_code == 403
    assert client.get(issues_url).status_code == 403
    assert client.post(issues_url, json={"title": "No"}).status_code == 403
    assert client.get(url).status_code == 403
    assert client.patch(url, json={"status": "Closed"}).status_code == 403
    assert client.post(f"{url}/reopen").status_code == 403
    assert client.post(f"{url}/comments", json={"body": "No"}).status_code == 403

    # Members get only ids and names, and never the full employee list.
    login(client, *OTHER)
    members = client.get(f"/projects/{project_id}/members").json()
    assert all(set(member) == {"id", "name"} for member in members)
    assert {"Admin User", "Employee One", "Employee Two"} <= {member["name"] for member in members}
    assert "Out Sider" not in [member["name"] for member in members]
    assert client.get("/employees").status_code == 403
    # Another person's task title stays hidden.
    assert client.get(url).json()["task_title"] is None
    login(client, *EMPLOYEE)
    assert client.get(url).json()["task_title"] == "Mine"

    # Linked tasks: own tasks only, and always from the same project.
    other_project, other_ids = make_board(client, "Members 2", ("Elsewhere", 2))
    login(client, *EMPLOYEE)
    assert client.post(issues_url, json={"title": "X", "task_id": ids["Theirs"]}).status_code == 422
    assert client.post(issues_url, json={"title": "X", "task_id": other_ids["Elsewhere"]}).status_code == 422
    assert client.post(issues_url, json={"title": "X", "assignee_id": 2}).status_code == 403
    assert client.post(issues_url, json={"title": "  "}).status_code == 422
    assert client.post(issues_url, json={"title": "X", "severity": "Huge"}).status_code == 422

    # Assignees must be active.
    login(client, *ADMIN)
    assert client.post(issues_url, json={"title": "X", "task_id": other_ids["Elsewhere"]}).status_code == 422
    assert client.patch(url, json={"assignee_id": 99999}).status_code == 422
    client.patch("/employees/3", json={"is_active": False})
    assert client.patch(url, json={"assignee_id": 3}).status_code == 422
    assert "Employee Two" not in [m["name"] for m in client.get(f"/projects/{project_id}/members").json()]
    client.patch("/employees/3", json={"is_active": True})
    assert client.get("/issues/99999").status_code == 404
    assert client.get("/projects/99999/issues").status_code == 404
    client.cookies.clear()
    assert client.get(url).status_code == 401

    # Losing the last task in the project also ends access.
    login(client, *ADMIN)
    client.delete(f"/tasks/{ids['Theirs']}")
    login(client, *OTHER)
    assert client.get(url).status_code == 403


def test_issue_notifications_and_mentions(client: TestClient):
    project_id, ids = make_board(client, "Alerts", ("Mine", 2), ("Theirs", 3))
    third_id, third = add_outsider(client, "issue-third@test.local")
    client.post(f"/projects/{project_id}/tasks", json={"title": "Third", "assignee_id": third_id})
    _, outsider = add_outsider(client, "issue-fourth@test.local")
    client.patch(f"/employees/{third_id}", json={"name": "Employee"})
    everyone = (ADMIN, EMPLOYEE, OTHER, third, outsider)
    for account in everyone:
        new_messages(client, account)

    # Raised by an employee: admins hear about it, other members do not.
    raise_issue(client, project_id, EMPLOYEE, task_id=ids["Mine"])
    assert new_messages(client, ADMIN) == ['Employee One raised issue "Bug" in Alerts']
    for account in (EMPLOYEE, OTHER, third, outsider):
        assert new_messages(client, account) == []

    # Raised by an admin: the assignee and the linked task's assignee get one message each.
    issue = raise_issue(client, project_id, ADMIN, task_id=ids["Mine"], assignee_id=3)
    url = f"/issues/{issue['id']}"
    assert new_messages(client, EMPLOYEE) == ['Admin User raised issue "Bug" in Alerts']
    assert client.get("/notifications").json()[0]["link"] == f"#/issues/{issue['id']}"
    assert new_messages(client, OTHER) == ['Admin User assigned you to issue "Bug"']
    assert new_messages(client, ADMIN) == []
    assert new_messages(client, third) == []

    # Assigning later notifies only the new assignee, and only on a real change.
    login(client, *ADMIN)
    client.patch(url, json={"assignee_id": 2})
    client.patch(url, json={"assignee_id": 2})
    assert new_messages(client, EMPLOYEE) == ['Admin User assigned you to issue "Bug"']
    assert new_messages(client, OTHER) == []

    # "@Employee One" does not also mention the member called "Employee".
    # Non-members, email-like text and the writer are not mentioned.
    login(client, *OTHER)
    body = "<b>Hi</b> @employee one, not me@Employee or @Out Sider or @Employee Two"
    commented = client.post(f"{url}/comments", json={"body": body})
    assert commented.status_code == 201
    assert commented.json()["comments"][0]["body"] == body
    assert commented.json()["comments"][0]["author_name"] == "Employee Two"
    assert commented.json()["activities"][0]["details"] == "Comment added"
    assert new_messages(client, EMPLOYEE) == ['Employee Two mentioned you in issue "Bug"']
    for account in (ADMIN, OTHER, third, outsider):
        assert new_messages(client, account) == []
    login(client, *OTHER)
    assert client.post(f"{url}/comments", json={"body": "  "}).status_code == 422
    assert client.post(f"{url}/comments", json={"body": "x" * 2001}).status_code == 422


def test_archived_issues_are_read_only_and_task_deletion_keeps_issues(client: TestClient, database):
    project_id, ids = make_board(client, "Issue archive", ("Linked", 2), ("Other", 2))
    issue = raise_issue(client, project_id, EMPLOYEE, task_id=ids["Linked"])
    url = f"/issues/{issue['id']}"
    login(client, *ADMIN)
    client.patch(url, json={"assignee_id": 2, "status": "Closed"})

    client.post(f"/projects/{project_id}/archive")
    login(client, *EMPLOYEE)
    assert client.get(url).json()["is_archived"] is True
    assert len(client.get(f"/projects/{project_id}/issues").json()) == 1
    assert client.post(f"/projects/{project_id}/issues", json={"title": "New"}).status_code == 409
    assert client.patch(url, json={"status": "Open"}).status_code == 409
    assert client.post(f"{url}/reopen").status_code == 409
    assert client.post(f"{url}/comments", json={"body": "Hi"}).status_code == 409
    login(client, *ADMIN)
    assert client.patch(url, json={"assignee_id": None}).status_code == 409

    client.post(f"/projects/{project_id}/restore")
    assert client.delete(f"/tasks/{ids['Linked']}").status_code == 204
    kept = client.get(url).json()
    assert (kept["task_id"], kept["title"], kept["status"]) == (None, "Bug", "Closed")
    assert kept["activities"][0]["details"] == "Link removed because the task was deleted"

    # Deleting the project deletes its issues, comments and history.
    client.post(f"{url}/comments", json={"body": "Hi"})
    assert client.delete(f"/projects/{project_id}").status_code == 204
    assert client.get(url).status_code == 404
    db = database()
    assert db.query(IssueComment).filter(IssueComment.issue_id == issue["id"]).count() == 0
    assert db.query(IssueActivity).filter(IssueActivity.issue_id == issue["id"]).count() == 0
    db.close()


def test_outside_assignee_can_open_only_their_issue(client: TestClient):
    project_id, ids = make_board(client, "Outside help", ("Secret task", 2))
    helper_id, helper = add_outsider(client, "issue-helper@test.local")
    issue = raise_issue(client, project_id, EMPLOYEE, task_id=ids["Secret task"])
    other_issue = raise_issue(client, project_id, EMPLOYEE)
    url = f"/issues/{issue['id']}"
    login(client, *helper)
    assert client.get(url).status_code == 403

    login(client, *ADMIN)
    assigned = client.patch(url, json={"assignee_id": helper_id})
    assert assigned.json()["assignee_name"] == "Out Sider"
    assert assigned.json()["is_project_member"] is True
    assert new_messages(client, helper) == ['Admin User assigned you to issue "Bug"']

    # They can work on this issue.
    opened = client.get(url).json()
    assert opened["is_project_member"] is False
    assert opened["task_title"] is None
    assert client.post(f"{url}/comments", json={"body": "Hi @Employee One"}).status_code == 201
    assert client.patch(url, json={"status": "Closed"}).status_code == 200
    assert client.post(f"{url}/reopen").status_code == 200
    assert client.patch(url, json={"assignee_id": None}).status_code == 403

    # They cannot see anything else.
    project_url = f"/projects/{project_id}"
    for path in (project_url, f"{project_url}/tasks", f"{project_url}/members", f"{project_url}/issues"):
        assert client.get(path).status_code == 403
    assert client.post(f"{project_url}/issues", json={"title": "No"}).status_code == 403
    assert client.get(f"/tasks/{ids['Secret task']}").status_code == 403
    assert client.get(f"/issues/{other_issue['id']}").status_code == 403
    assert client.get("/employees").status_code == 403
    assert project_id not in [project["id"] for project in client.get("/projects").json()]

    # Members can mention the assignee on this issue, but not on other issues.
    login(client, *EMPLOYEE)
    client.post(f"{url}/comments", json={"body": "Thanks @Out Sider"})
    client.post(f"/issues/{other_issue['id']}/comments", json={"body": "Hi @Out Sider"})
    assert new_messages(client, helper) == ['Employee One mentioned you in issue "Bug"']

    # Archived projects are read-only for them too.
    login(client, *ADMIN)
    client.post(f"{project_url}/archive")
    login(client, *helper)
    assert client.get(url).status_code == 200
    assert client.post(f"{url}/comments", json={"body": "Hi"}).status_code == 409
    login(client, *ADMIN)
    client.post(f"{project_url}/restore")

    # Reassigning the issue ends their access.
    assert client.patch(url, json={"assignee_id": 2}).status_code == 200
    login(client, *helper)
    assert client.get(url).status_code == 403
    assert client.post(f"{url}/comments", json={"body": "Hi"}).status_code == 403
    assert client.patch(url, json={"status": "Closed"}).status_code == 403
    assert client.post(f"{url}/reopen").status_code == 403


PNG = b"\x89PNG\r\n\x1a\n" + b"picture"


def upload(client: TestClient, url: str, name: str = "photo.png", content: bytes = PNG):
    return client.post(f"{url}/attachments", params={"name": name}, content=content)


def stored_files(storage_dir) -> list[bytes]:
    return [path.read_bytes() for path in storage_dir.iterdir()] if storage_dir.exists() else []


def test_upload_checks_real_type_and_size(client: TestClient, storage_dir):
    project_id, ids = make_board(client, "Uploads", ("Task", 2))
    url = f"/projects/{project_id}"

    # The contents decide the type, not the name or the browser's type.
    for content in (b"just text", b"", b"<svg></svg>", b"RIFF1234WAVE"):
        fake = client.post(
            f"{url}/attachments?name=photo.png", content=content, headers={"Content-Type": "image/png"}
        )
        assert fake.status_code == 415
        assert fake.json()["detail"] == "Only PNG, JPEG, WebP and PDF files are allowed"

    limit = 10 * 1024 * 1024
    too_large = upload(client, url, content=PNG + b"x" * limit)
    assert too_large.status_code == 413
    assert "10 MB" in too_large.json()["detail"]
    assert stored_files(storage_dir) == []
    assert upload(client, url, content=PNG.ljust(limit, b"x")).json()["size"] == limit

    for content, content_type in (
        (PNG, "image/png"),
        (b"\xff\xd8\xff\xe0", "image/jpeg"),
        (b"RIFF1234WEBP", "image/webp"),
        (b"%PDF-1.7", "application/pdf"),
    ):
        created = upload(client, url, "notes.txt", content)
        assert created.status_code == 201
        assert created.json()["content_type"] == content_type
        download = client.get(f"/attachments/{created.json()['id']}/download")
        assert download.content == content
        assert download.headers["content-type"] == content_type
        assert download.headers["x-content-type-options"] == "nosniff"
        assert download.headers["content-disposition"].startswith("attachment")

    # The name is only text. The stored file has a random name inside the storage folder.
    created = upload(client, url, '../../evil"\r\nX-Bad: 1.png').json()
    assert created["name"] == '../../evil"X-Bad: 1.png'
    assert "x-bad" not in client.get(f"/attachments/{created['id']}/download").headers
    assert not (storage_dir.parent.parent / "evil").exists()
    assert all(len(path.name) == 32 for path in storage_dir.iterdir())
    assert upload(client, url, "x" * 300).json()["name"] == "x" * 255
    # A stream without a length is stopped too.
    assert client.post(f"{url}/attachments?name=a", content=(PNG * 1000 for _ in range(1000))).status_code == 413


def test_file_permissions(client: TestClient):
    project_id, ids = make_board(client, "File access", ("Mine", 2), ("Theirs", 3))
    project_url, mine, theirs = f"/projects/{project_id}", f"/tasks/{ids['Mine']}", f"/tasks/{ids['Theirs']}"
    outsider_id, outsider = add_outsider(client, "file-outsider@test.local")
    issue = raise_issue(client, project_id, ADMIN, assignee_id=outsider_id)
    project_file = upload(client, project_url, "project.png").json()
    their_file = upload(client, theirs, "theirs.png").json()

    login(client, *EMPLOYEE)
    my_file = upload(client, mine, "mine.png").json()
    assert (my_file["task_title"], my_file["uploader_name"]) == ("Mine", "Employee One")
    my_project_file = upload(client, project_url, "shared.png").json()

    # Employees see project files and files of their own tasks only.
    names = [item["name"] for item in client.get(f"{project_url}/attachments").json()]
    assert names == ["shared.png", "mine.png", "project.png"]
    assert [item["name"] for item in client.get(f"{mine}/attachments").json()] == ["mine.png"]
    assert client.get(f"/attachments/{project_file['id']}/download").status_code == 200
    assert client.get(f"/attachments/{their_file['id']}/download").status_code == 403
    assert client.delete(f"/attachments/{their_file['id']}").status_code == 403
    assert client.get(f"{theirs}/attachments").status_code == 403
    assert upload(client, theirs).status_code == 403

    # Only the uploader or an admin can delete.
    assert client.delete(f"/attachments/{project_file['id']}").status_code == 403
    assert client.delete(f"/attachments/{my_project_file['id']}").status_code == 204
    assert client.get(f"/attachments/{my_project_file['id']}/download").status_code == 404

    # An outside issue assignee can open the issue, but gets no files.
    login(client, *outsider)
    assert client.get(f"/issues/{issue['id']}").status_code == 200
    for url in (project_url, mine):
        assert client.get(f"{url}/attachments").status_code == 403
        assert upload(client, url).status_code == 403
    assert client.get(f"/attachments/{project_file['id']}/download").status_code == 403
    assert client.delete(f"/attachments/{project_file['id']}").status_code == 403

    # Task files follow the task to its new assignee, even for the uploader.
    login(client, *ADMIN)
    assert len(client.get(f"{project_url}/attachments").json()) == 3
    client.patch(mine, json={"assignee_id": 3})
    login(client, *OTHER)
    assert client.get(f"/attachments/{my_file['id']}/download").status_code == 200
    assert client.delete(f"/attachments/{my_file['id']}").status_code == 403
    login(client, *EMPLOYEE)
    assert client.get(f"/attachments/{my_file['id']}/download").status_code == 403

    client.cookies.clear()
    assert client.get(f"/attachments/{project_file['id']}/download").status_code == 401
    assert upload(client, project_url).status_code == 401


def test_archived_files_and_deleting_stored_files(client: TestClient, storage_dir):
    project_id, ids = make_board(client, "File cleanup", ("One", 2), ("Two", 2))
    project_url = f"/projects/{project_id}"
    one = upload(client, f"/tasks/{ids['One']}", content=PNG + b"1").json()
    upload(client, f"/tasks/{ids['Two']}", content=PNG + b"2")
    upload(client, project_url, content=PNG + b"3")
    last = upload(client, project_url, content=PNG + b"4").json()

    # Archived: view and download only.
    client.post(f"{project_url}/archive")
    assert len(client.get(f"{project_url}/attachments").json()) == 4
    assert client.get(f"/attachments/{one['id']}/download").status_code == 200
    assert upload(client, project_url).status_code == 409
    assert upload(client, f"/tasks/{ids['One']}").status_code == 409
    assert client.delete(f"/attachments/{one['id']}").status_code == 409
    assert len(stored_files(storage_dir)) == 4
    client.post(f"{project_url}/restore")

    # Deleting a file, a task or a project also deletes the stored files.
    assert client.delete(f"/attachments/{last['id']}").status_code == 204
    assert sorted(stored_files(storage_dir)) == [PNG + b"1", PNG + b"2", PNG + b"3"]
    assert client.delete(f"/tasks/{ids['One']}").status_code == 204
    assert sorted(stored_files(storage_dir)) == [PNG + b"2", PNG + b"3"]
    assert client.get(f"/attachments/{one['id']}/download").status_code == 404
    assert client.delete(project_url).status_code == 204
    assert stored_files(storage_dir) == []


def test_admin_announcements_reach_the_chosen_people(client: TestClient):
    login(client, *ADMIN)
    people = client.get("/employees").json()
    active_others = [p for p in people if p["is_active"] and p["email"] != ADMIN[0]]
    inactive_id, _ = add_outsider(client, "announce-inactive@test.local")
    client.patch(f"/employees/{inactive_id}", json={"is_active": False})
    for account in (ADMIN, EMPLOYEE, OTHER):
        new_messages(client, account)

    def send(**data):
        return client.post("/notifications/announcements", json=data)

    # Everyone means all active users except the sender.
    login(client, *ADMIN)
    sent = send(message="  <b>Office</b> closed  ", everyone=True)
    assert (sent.status_code, sent.json()) == (201, {"sent": len(active_others)})
    text = "Announcement from Admin User: <b>Office</b> closed"
    assert new_messages(client, ADMIN) == []
    assert new_messages(client, EMPLOYEE) == [text]
    assert client.get("/notifications").json()[0]["link"] == "#/notifications"
    assert new_messages(client, OTHER) == [text]

    # Specific people: the sender, deactivated and unknown people and duplicates are skipped.
    login(client, *ADMIN)
    assert send(message="Hi", user_ids=[2, 2, 1, inactive_id, 99999]).json() == {"sent": 1}
    assert new_messages(client, EMPLOYEE) == ["Announcement from Admin User: Hi"]
    assert new_messages(client, OTHER) == []

    login(client, *ADMIN)
    assert send(message="x" * 300, user_ids=[2]).status_code == 201
    for data in (
        {"message": "   ", "everyone": True},
        {"message": "x" * 301, "everyone": True},
        {"message": "Hi"},
        {"message": "Hi", "user_ids": []},
        {"message": "Hi", "user_ids": [1, inactive_id]},
        {"everyone": True},
    ):
        assert send(**data).status_code == 422
    assert send(message="Hi").json()["detail"] == "Select at least one active person other than yourself"

    # Only admins can send.
    assert new_messages(client, EMPLOYEE) == ["Announcement from Admin User: " + "x" * 300]
    assert send(message="Hi", everyone=True).status_code == 403
    client.cookies.clear()
    assert send(message="Hi", everyone=True).status_code == 401
    assert new_messages(client, OTHER) == []


def test_admin_dashboard_matches_the_lists_and_skips_archived_projects(client: TestClient, database):
    login(client, *ADMIN)
    before = client.get("/dashboard").json()
    today = utc_now().date()
    project_id, ids = make_board(client, "Dash", ("A", 2), ("B", 2), ("C", 3), ("D", 3))
    client.patch(f"/tasks/{ids['A']}", json={"status": "Completed"})
    client.patch(f"/tasks/{ids['B']}", json={"status": "Review"})
    db = database()
    # A is completed and D is due today, so only B and C are overdue.
    for title, days in (("A", -5), ("B", -1), ("C", -2), ("D", 0)):
        db.query(Task).filter(Task.id == ids[title]).update({"due_date": today + timedelta(days=days)})
    db.commit()
    db.close()
    for severity, status in (("Critical", "Open"), ("Critical", "In Progress"), ("Low", "Closed"), ("High", "Resolved")):
        issue = raise_issue(client, project_id, ADMIN, severity=severity)
        client.patch(f"/issues/{issue['id']}", json={"status": status})

    def counts(data: dict, key: str, name: str) -> dict:
        return {row[name]: row["count"] for row in data[key]}

    after = client.get("/dashboard").json()
    assert after["active_projects"] == before["active_projects"] + 1 == len(client.get("/projects").json())
    assert after["total_tasks"] == before["total_tasks"] + 4
    assert after["overdue_tasks"] == before["overdue_tasks"] + 2
    assert after["open_issues"] == before["open_issues"] + 2
    status_before = counts(before, "tasks_by_status", "status")
    assert counts(after, "tasks_by_status", "status") == {
        "Todo": status_before["Todo"] + 2,
        "In Progress": status_before["In Progress"],
        "Review": status_before["Review"] + 1,
        "Completed": status_before["Completed"] + 1,
    }
    assert sum(counts(after, "tasks_by_status", "status").values()) == after["total_tasks"]
    severity_before = counts(before, "open_issues_by_severity", "severity")
    assert list(severity_before) == ["Critical", "High", "Medium", "Low"]
    assert counts(after, "open_issues_by_severity", "severity") == {
        **severity_before, "Critical": severity_before["Critical"] + 2,
    }
    assert {"id": project_id, "name": "Dash", "total_tasks": 4, "completed_tasks": 1} in after["projects"]

    # The browser's date decides what is overdue.
    tomorrow = client.get("/dashboard", params={"today": str(today + timedelta(days=1))}).json()
    assert tomorrow["overdue_tasks"] >= after["overdue_tasks"] + 1

    def open_tasks(data: dict) -> dict:
        return {person["id"]: person["open_tasks"] for person in data["workload"]}

    assert open_tasks(after)[2] == open_tasks(before)[2] + 1
    assert open_tasks(after)[3] == open_tasks(before)[3] + 2
    loads = [person["open_tasks"] for person in after["workload"]]
    assert loads == sorted(loads, reverse=True)
    client.patch("/employees/3", json={"is_active": False})
    assert 3 not in open_tasks(client.get("/dashboard").json())
    client.patch("/employees/3", json={"is_active": True})

    # Archiving removes the project from every number.
    client.post(f"/projects/{project_id}/archive")
    assert client.get("/dashboard").json() == before


def test_employee_dashboard_shows_only_own_data(client: TestClient, database):
    worker_id, worker = add_outsider(client, "dash-worker@test.local")
    login(client, *worker)
    assert client.get("/dashboard").json() == {
        "active_projects": 0, "total_tasks": 0, "completed_tasks": 0,
        "tasks_by_status": [
            {"status": status, "count": 0} for status in ("Todo", "In Progress", "Review", "Completed")
        ],
        "overdue_tasks": [],
        "due_soon_tasks": [], "assigned_issues": [], "recent_notifications": [],
    }

    today = utc_now().date()
    project_id, ids = make_board(
        client, "Own dash", ("Late", worker_id), ("Today", worker_id), ("Three", worker_id),
        ("Four", worker_id), ("Done", worker_id), ("No date", worker_id), ("Theirs", 2),
    )
    db = database()
    for title, days in (("Late", -1), ("Today", 0), ("Three", 3), ("Four", 4), ("Done", -1), ("Theirs", -1)):
        db.query(Task).filter(Task.id == ids[title]).update({"due_date": today + timedelta(days=days)})
    db.commit()
    db.close()
    client.patch(f"/tasks/{ids['Done']}", json={"status": "Completed"})
    # One issue in a project the worker is not in, one closed, and one for somebody else.
    outside_id, _ = make_board(client, "Not theirs", ("X", 2))
    outside = raise_issue(client, outside_id, ADMIN, title="Outside", assignee_id=worker_id)
    closed = raise_issue(client, project_id, ADMIN, title="Closed", assignee_id=worker_id)
    client.patch(f"/issues/{closed['id']}", json={"status": "Closed"})
    raise_issue(client, project_id, ADMIN, title="Other", assignee_id=2)

    login(client, *worker)
    data = client.get("/dashboard").json()
    assert (data["active_projects"], data["total_tasks"], data["completed_tasks"]) == (1, 6, 1)
    assert [row["count"] for row in data["tasks_by_status"]] == [5, 0, 0, 1]
    assert [task["title"] for task in data["overdue_tasks"]] == ["Late"]
    assert data["overdue_tasks"][0]["project_name"] == "Own dash"
    assert [task["title"] for task in data["due_soon_tasks"]] == ["Today", "Three"]
    assert data["assigned_issues"] == [
        {"id": outside["id"], "title": "Outside", "severity": "Medium", "status": "Open"}
    ]
    assert client.get(f"/issues/{outside['id']}").status_code == 200
    assert data["recent_notifications"] == client.get("/notifications").json()[:5]
    assert len(data["recent_notifications"]) == 5

    login(client, *ADMIN)
    for archived_id in (project_id, outside_id):
        client.post(f"/projects/{archived_id}/archive")
    login(client, *worker)
    data = client.get("/dashboard").json()
    assert (data["active_projects"], data["total_tasks"], data["completed_tasks"]) == (0, 0, 0)
    assert data["overdue_tasks"] == data["due_soon_tasks"] == data["assigned_issues"] == []
