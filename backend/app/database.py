from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker


DATABASE_PATH = Path(__file__).resolve().parent.parent / "task_management.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(db_connection, _connection_record):
    del _connection_record
    cursor = db_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class Base(DeclarativeBase):
    pass


def upgrade_sqlite_schema() -> None:
    """Additive schema updates for existing local SQLite databases."""
    with engine.begin() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("tasks")}
        if "due_date" not in columns:
            connection.execute(text("ALTER TABLE tasks ADD COLUMN due_date DATE"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
