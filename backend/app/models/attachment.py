from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.employee import Employee
    from app.models.project import Project
    from app.models.task import Task


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Empty for a project file.
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True, index=True
    )
    uploader_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    # The original name. Only shown as text, never used as a path.
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # Found from the file's contents, not from its name.
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    size: Mapped[int] = mapped_column(nullable=False)
    # The random name of the file in backend/storage/.
    storage_key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="attachments")
    task: Mapped["Task | None"] = relationship(back_populates="attachments")
    uploader: Mapped["Employee"] = relationship()

    @property
    def task_title(self) -> str | None:
        return self.task.title if self.task else None

    @property
    def uploader_name(self) -> str:
        return self.uploader.name
