from datetime import datetime, timezone
import os
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from dotenv import load_dotenv


DATABASE_PATH = Path(__file__).resolve().parent.parent / "task_management.db"
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATABASE_PATH.as_posix()}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL.removeprefix("postgres://")
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(db_connection, _connection_record):
        del _connection_record
        cursor = db_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class Base(DeclarativeBase):
    pass


def allow_review_status(connection) -> None:
    """Replace the old status rule in PostgreSQL. No task rows are changed."""
    for rule in inspect(connection).get_check_constraints("tasks"):
        if "In Progress" in rule["sqltext"] and "Review" not in rule["sqltext"]:
            connection.execute(text(f'ALTER TABLE tasks DROP CONSTRAINT "{rule["name"]}"'))
            connection.execute(text(
                "ALTER TABLE tasks ADD CONSTRAINT ck_tasks_status "
                "CHECK (status IN ('Todo', 'In Progress', 'Review', 'Completed'))"
            ))


def upgrade_schema() -> None:
    """Additive schema updates for existing SQLite and PostgreSQL databases."""
    with engine.begin() as connection:
        task_columns = {column["name"] for column in inspect(connection).get_columns("tasks")}
        employee_columns = {column["name"] for column in inspect(connection).get_columns("employees")}
        if "due_date" not in task_columns:
            connection.execute(text("ALTER TABLE tasks ADD COLUMN due_date DATE"))
        project_columns = {column["name"] for column in inspect(connection).get_columns("projects")}
        if "archived_at" not in project_columns:
            connection.execute(text("ALTER TABLE projects ADD COLUMN archived_at TIMESTAMP WITH TIME ZONE"))
        if "archived_by" not in project_columns:
            connection.execute(text("ALTER TABLE projects ADD COLUMN archived_by INTEGER REFERENCES employees(id)"))
        if "position" not in task_columns:
            connection.execute(text("ALTER TABLE tasks ADD COLUMN position INTEGER NOT NULL DEFAULT 0"))
            # Keep the order the board had before: newest first in each column.
            connection.execute(text("""
                UPDATE tasks SET position = (
                    SELECT COUNT(*) FROM tasks AS other
                    WHERE other.project_id = tasks.project_id
                      AND other.status = tasks.status
                      AND (other.created_at > tasks.created_at
                           OR (other.created_at = tasks.created_at AND other.id > tasks.id))
                )
            """))
        if connection.dialect.name == "postgresql":
            allow_review_status(connection)
        additions = {
            "password_hash": "VARCHAR(255)",
            "role": "VARCHAR(20) NOT NULL DEFAULT 'employee'",
            "is_active": "BOOLEAN NOT NULL DEFAULT TRUE",
            "department": "VARCHAR(100)",
            "designation": "VARCHAR(100)",
            "profile_picture": "VARCHAR(500)",
            "created_at": "TIMESTAMP WITH TIME ZONE",
        }
        for name, sql_type in additions.items():
            if name not in employee_columns:
                connection.execute(text(f"ALTER TABLE employees ADD COLUMN {name} {sql_type}"))
        connection.execute(text("UPDATE employees SET role = 'employee' WHERE role IS NULL"))
        connection.execute(text("UPDATE employees SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
