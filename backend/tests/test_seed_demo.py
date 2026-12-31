from datetime import timedelta

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import seed_demo as demo
from app import storage
from app.database import Base, utc_now
from app.demo_data import FILES, ISSUES, PROJECTS
from app.models import Attachment, Employee, Issue, IssueActivity, Notification, Project, Task, TaskActivity
from app.services.dashboard_service import get_admin_dashboard, get_employee_dashboard
from app.services.issue_service import can_open_issue
from app.services.project_service import is_project_member


@pytest.fixture
def db(tmp_path, monkeypatch):
    """A database that already has the user's own data in it."""
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path / "storage")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False) as session:
        # A demo account that the user has changed, a real person and a project
        # with the same name as a demo project.
        session.add_all([
            Employee(id=1, name="Asha R.", email="asha@example.com", password_hash="changed", role="employee", department="Art"),
            Employee(id=2, name="Real Admin", email="real@company.com", password_hash="x", role="admin"),
            Project(id=1, name="Website redesign", description="My own project"),
        ])
        session.flush()
        session.add(Task(id=1, project_id=1, assignee_id=2, title="My own task"))
        session.add(Notification(id=1, user_id=2, message="Mine", link="#/"))
        session.commit()
        yield session
    engine.dispose()


def all_rows(db: Session) -> dict[str, list[tuple]]:
    return {
        table.name: [tuple(row) for row in db.execute(select(table).order_by(table.c.id))]
        for table in Base.metadata.sorted_tables
    }


def person(db: Session, name: str) -> Employee:
    return db.query(Employee).filter(Employee.email == f"{name}@example.com").one()


def test_demo_data_keeps_existing_rows_and_is_added_once(db, tmp_path):
    before = all_rows(db)
    assert demo.seed_demo(db) is True
    after = all_rows(db)
    for table, rows in before.items():
        assert after[table][:len(rows)] == rows
    # Nobody outside the demo gets a notification.
    assert db.query(Notification).filter(Notification.user_id == 2).count() == 1

    assert demo.seed_demo(db) is False
    # Still not added again after a demo project was renamed.
    db.query(Project).filter(Project.name == "Cloud migration").update({"name": "Renamed"})
    db.commit()
    assert demo.seed_demo(db) is False
    assert len(all_rows(db)["tasks"]) == len(after["tasks"])
    assert len(list((tmp_path / "storage").iterdir())) == len(FILES)


def test_failed_run_leaves_no_rows_and_no_files(db, tmp_path, monkeypatch):
    before = all_rows(db)
    monkeypatch.setattr(demo, "FILES", [*FILES, ("Missing project", None, "ben", 1, "x.pdf", ["x"])])
    with pytest.raises(KeyError):
        demo.seed_demo(db)
    assert all_rows(db) == before
    assert list((tmp_path / "storage").iterdir()) == []


def test_demo_numbers_and_workload_colours(db):
    demo.seed_demo(db)
    today = utc_now().date()
    data = get_admin_dashboard(db, today)
    assert db.query(Employee).filter(Employee.email.like("%@example.com")).count() == 22
    assert data.active_projects == 14 + 1  # and the user's own project
    assert db.query(Project).filter(Project.archived_at.is_not(None)).count() == 4
    assert all(row.count for row in data.tasks_by_status)
    assert data.overdue_tasks == 10
    assert all(row.count for row in data.open_issues_by_severity if row.severity != "Low")
    for column, values in ((Issue.status, 4), (Issue.severity, 4)):
        assert len(db.query(column).distinct().all()) == values

    open_tasks = {row.name: row.open_tasks for row in data.workload}
    assert open_tasks["Ben Smith"] == 8  # red
    assert (open_tasks["Ravi Kumar"], open_tasks["Asha R."]) == (6, 5)  # amber
    assert open_tasks["Maya Patel"] == 3  # green

    # The same tasks are overdue or due soon in every time zone.
    for name in ("asha", "ben", "ravi", "daniel", "hannah"):
        views = [get_employee_dashboard(db, person(db, name), today + timedelta(days=days)) for days in (-1, 0, 1)]
        assert len({len(view.overdue_tasks) for view in views}) == 1


def test_demo_dates_are_in_a_sensible_order(db):
    demo.seed_demo(db)
    now = utc_now().replace(tzinfo=None)
    for project in db.query(Project).filter(Project.id > 1):
        for task in project.tasks:
            times = [activity.created_at for activity in task.activities]
            assert project.created_at < times[0] == task.created_at
            assert times == sorted(set(times)) and times[-1] == task.updated_at < now
            assert task.due_date >= task.created_at.date()
            if project.archived_at:
                assert task.status == "Completed" and times[-1] < project.archived_at < now
        for issue in project.issues:
            history = list(reversed(issue.activities))
            times = [activity.created_at for activity in history]
            assert project.created_at < issue.created_at == times[0]
            assert times == sorted(times) and times[-1] < (project.archived_at or now)
            comment_times = [activity.created_at for activity in history if activity.details == "Comment added"]
            assert [comment.created_at for comment in issue.comments] == comment_times
            if issue.task:
                assert issue.task.created_at < issue.created_at
    messages = db.query(Notification).filter(Notification.id > 1).order_by(Notification.id).all()
    assert [item.created_at for item in messages] == sorted(item.created_at for item in messages)
    assert all(item.created_at < item.read_at < now for item in messages if item.read_at)
    assert {item.read_at is None for item in messages} == {True, False}


def test_demo_follows_the_permission_rules(db):
    demo.seed_demo(db)
    issues = db.query(Issue).all()
    assert len(issues) == len(ISSUES) == 35
    assert sum(len(project["tasks"]) for project in PROJECTS) == 123
    for issue in issues:
        assert is_project_member(db, issue.project_id, issue.reporter)
        for activity in issue.activities:
            assert can_open_issue(db, issue, activity.actor)
            if activity.details.startswith("Status changed"):
                reopened = activity.details.endswith("to Open")
                allowed = [issue.assignee_id] + ([issue.reporter_id] if reopened else [])
                assert activity.actor.role == "admin" or activity.actor_id in allowed
    for item in db.query(Notification).filter(Notification.message.contains("mentioned you")):
        issue = db.get(Issue, int(item.link.split("/")[-1]))
        assert can_open_issue(db, issue, db.get(Employee, item.user_id))

    network = db.query(Issue).filter(Issue.title == "Office network is down").one()
    assert network.assignee.department == "Infrastructure"
    assert not is_project_member(db, network.project_id, network.assignee)

    for file in db.query(Attachment):
        assert is_project_member(db, file.project_id, file.uploader)
        assert file.task is None or file.task.assignee_id == file.uploader_id
        content = storage.get_stored_path(file.storage_key).read_bytes()
        assert len(content) == file.size
        assert file.content_type == ("image/png" if file.name.endswith(".png") else "application/pdf")
    assert all(task.description for task in db.query(Task).filter(Task.id > 1))
    assert db.query(TaskActivity).count() and db.query(IssueActivity).count()
