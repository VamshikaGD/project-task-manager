"""Fill the app with demo data for a presentation: python -m app.seed_demo

It only adds rows, never changes or deletes any, and does nothing when the demo
projects are already there. The content is in demo_data.py.
"""

import struct
import zlib
from datetime import datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine, upgrade_schema, utc_now
from app.demo_data import ANNOUNCEMENTS, FILES, ISSUES, NEW_EMPLOYEES, PROJECTS, TASK_DETAILS
from app.models import (
    Attachment,
    Employee,
    Issue,
    IssueActivity,
    IssueComment,
    Notification,
    Project,
    Task,
    TaskActivity,
)
from app.schemas.employee import EmployeeCreate
from app.security import hash_password
from app.seed import SEED_EMPLOYEES
from app.services.attachment_service import detect_type
from app.services.issue_service import find_mentioned
from app.storage import delete_stored_files, store_file

STATUS_ORDER = ["Todo", "In Progress", "Review", "Completed"]
READ_AFTER_DAYS = 3
ADMIN = EmployeeCreate(
    name="TaskFlow Admin", email="admin@taskflow.local", password="AdminPass123!",
    role="admin", department="Operations", designation="Administrator",
)


def at(days_ago: int, hour: int = 5) -> datetime:
    """A time on an earlier day. One day ago or more is never in the future."""
    day = utc_now().date() - timedelta(days=days_ago)
    return datetime.combine(day, time(hour), tzinfo=timezone.utc)


def spread(first: int, last: int, count: int) -> list[datetime]:
    """Times in order, from "first" days ago to "last" days ago. A later step also
    gets a later hour, so steps on the same day stay in order."""
    return [at(first - (first - last) * i // max(count - 1, 1), 5 + i) for i in range(count)]


def make_png(boxes: list[tuple], width: int = 640, height: int = 400) -> bytes:
    """A white picture with coloured boxes."""
    rows = [bytearray(b"\xff\xff\xff" * width) for _ in range(height)]
    for x, y, box_width, box_height, colour in boxes:
        for row in rows[y:y + box_height]:
            row[x * 3:(x + box_width) * 3] = bytes(colour) * box_width

    def chunk(name: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    pixels = b"".join(b"\0" + row for row in rows)
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")
    )


def make_pdf(lines: list[str]) -> bytes:
    """One page of text. The lines must not contain brackets or backslashes."""
    text = "BT /F1 18 Tf 60 760 Td 28 TL " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = "%PDF-1.4\n", []
    for number, content in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n{content}\nendobj\n"
    table = "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    size = len(objects) + 1
    return (
        f"{pdf}xref\n0 {size}\n0000000000 65535 f \n{table}"
        f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{len(pdf)}\n%%EOF\n"
    ).encode("ascii")


def is_loaded(db: Session) -> bool:
    """Name and description must both match, so a project of your own with the same
    name does not count."""
    names = [project["name"] for project in PROJECTS]
    descriptions = {project["name"]: project["description"] for project in PROJECTS}
    found = db.query(Project).filter(Project.name.in_(names)).all()
    return any(project.description == descriptions[project.name] for project in found)


def add_people(db: Session) -> dict[str, Employee]:
    """Use the accounts that exist, exactly as they are, and add the missing ones."""
    people = {}
    for data in [ADMIN, *SEED_EMPLOYEES, *NEW_EMPLOYEES]:
        person = db.query(Employee).filter(Employee.email == data.email).first()
        if person is None:
            person = Employee(
                name=data.name,
                email=data.email,
                password_hash=hash_password(data.password),
                role=data.role,
                department=data.department,
                designation=data.designation,
                created_at=at(160),
            )
            db.add(person)
        people[data.email.split("@")[0]] = person
    db.flush()
    return people


def message(user: Employee, text: str, link: str, created_at: datetime) -> Notification:
    """Older messages are already read."""
    is_read = created_at < at(READ_AFTER_DAYS - 1, 0)
    return Notification(
        user_id=user.id,
        message=text,
        link=link,
        created_at=created_at,
        read_at=created_at + timedelta(hours=3) if is_read else None,
    )


def add_project(db: Session, data: dict, people: dict[str, Employee]) -> tuple[Project, list[Notification]]:
    admin = people["admin"]
    project = Project(name=data["name"], description=data["description"], created_at=at(data["created"], 4))
    if "archived" in data:
        project.archived_at = at(data["archived"], 15)
        project.archived_by = admin.id
    db.add(project)
    db.flush()

    link = f"#/projects/{project.id}"
    messages = []
    next_position = dict.fromkeys(STATUS_ORDER, 0)
    for title, name, status, priority, created, due in data["tasks"]:
        assignee = people[name]
        # The task went through every status up to its current one.
        statuses = STATUS_ORDER[:STATUS_ORDER.index(status) + 1]
        times = spread(created, max(created // 3, 1), len(statuses))
        task = Task(
            project_id=project.id,
            assignee_id=assignee.id,
            title=title,
            description=TASK_DETAILS[title],
            status=status,
            priority=priority,
            position=next_position[status],
            due_date=utc_now().date() + timedelta(days=due),
            created_at=times[0],
            updated_at=times[-1],
        )
        next_position[status] += 1
        task.activities.append(TaskActivity(action="created", details="Task created", created_at=times[0]))
        messages.append(message(assignee, f'{admin.name} assigned you to "{title}" in {project.name}', link, times[0]))
        for old, new, when in zip(statuses, statuses[1:], times[1:]):
            task.activities.append(
                TaskActivity(action="status", details=f"Status changed from {old} to {new}", created_at=when)
            )
            old_label = "To Do" if old == "Todo" else old
            messages.append(message(admin, f'{assignee.name} moved "{title}" from {old_label} to {new}', link, when))
        db.add(task)
    db.flush()
    return project, messages


def add_issue(db: Session, data: dict, project: Project, people: dict[str, Employee]) -> list[Notification]:
    admin = people["admin"]
    reporter = people[data["reporter"]]
    assignee = people[data["assignee"]] if data["assignee"] else None
    task = next((task for task in project.tasks if task.title == data.get("task")), None)
    # Raising and assigning come before the steps in the list.
    raised_at, assigned_at, *step_times = spread(data["raised"], data["last"], len(data["steps"]) + 2)

    issue = Issue(
        project_id=project.id,
        task_id=task.id if task else None,
        reporter_id=reporter.id,
        assignee_id=assignee.id if assignee else None,
        title=data["title"],
        description=data["description"],
        severity=data["severity"],
        status="Open",
        created_at=raised_at,
        updated_at=assigned_at if assignee else raised_at,
    )
    messages = []
    history = [(reporter, "Issue raised", raised_at)]
    if reporter is admin:
        assigned_at = raised_at
        history.append((admin, f"Assigned to {assignee.name}", assigned_at))
    elif assignee:
        history.append((admin, f"Assignee changed from Unassigned to {assignee.name}", assigned_at))

    mentions = []
    for (name, kind, value), when in zip(data["steps"], step_times):
        actor = people[name]
        if kind == "status":
            history.append((actor, f"Status changed from {issue.status} to {value}", when))
            issue.status = value
            issue.updated_at = when
        else:
            body = value.format(**{key: f"@{person.name}" for key, person in people.items()})
            issue.comments.append(IssueComment(author_id=actor.id, body=body, created_at=when))
            history.append((actor, "Comment added", when))
            mentions += [(user, actor, when) for user in find_mentioned(body, list(people.values()))]
    db.add(issue)
    db.flush()  # Gives the issue its id, which the history and links need.

    db.add_all([
        IssueActivity(issue_id=issue.id, actor_id=actor.id, details=details, created_at=when)
        for actor, details, when in history
    ])
    link = f"#/issues/{issue.id}"
    if reporter is not admin:
        messages.append(message(admin, f'{reporter.name} raised issue "{issue.title}" in {project.name}', link, raised_at))
    if assignee:
        messages.append(message(assignee, f'{admin.name} assigned you to issue "{issue.title}"', link, assigned_at))
    for user, actor, when in mentions:
        messages.append(message(user, f'{actor.name} mentioned you in issue "{issue.title}"', link, when))
    return messages


def add_announcements(people: dict[str, Employee]) -> list[Notification]:
    """Only demo people get these, so nobody else's bell changes."""
    admin = people["admin"]
    return [
        message(people[name], f"Announcement from {admin.name}: {text}", "#/notifications", at(days_ago, 13))
        for days_ago, text, names in ANNOUNCEMENTS
        for name in (names or people)
        if people[name] is not admin
    ]


def add_file(db: Session, file: tuple, projects: dict[str, Project], people: dict[str, Employee]) -> str:
    """Save one sample file and return its storage key."""
    project_name, task_title, uploader, days_ago, name, contents = file
    project = projects[project_name]
    task = next((task for task in project.tasks if task.title == task_title), None)
    content = make_png(contents) if name.endswith(".png") else make_pdf(contents)
    storage_key = store_file(content)
    db.add(Attachment(
        project_id=project.id,
        task_id=task.id if task else None,
        uploader_id=people[uploader].id,
        name=name,
        content_type=detect_type(content),
        size=len(content),
        storage_key=storage_key,
        created_at=at(days_ago, 12),
    ))
    return storage_key


def seed_demo(db: Session) -> bool:
    """Add everything in one transaction. Returns False when it is already there."""
    if is_loaded(db):
        return False
    storage_keys = []
    try:
        people = add_people(db)
        projects, messages = {}, []
        for data in PROJECTS:
            projects[data["name"]], project_messages = add_project(db, data, people)
            messages += project_messages
        for data in ISSUES:
            messages += add_issue(db, data, projects[data["project"]], people)
        messages += add_announcements(people)
        # The app shows the highest id first, so save the oldest message first.
        db.add_all(sorted(messages, key=lambda item: item.created_at))
        for file in FILES:
            storage_keys.append(add_file(db, file, projects, people))
        db.commit()
    except Exception:
        # Keep nothing from a failed run: no rows and no files.
        db.rollback()
        delete_stored_files(storage_keys)
        raise
    return True


def main() -> None:
    Base.metadata.create_all(bind=engine)
    upgrade_schema()
    db = SessionLocal()
    try:
        if seed_demo(db):
            print("Demo data added.")
        else:
            print("The demo data is already there. Nothing was changed.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
