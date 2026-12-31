from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, utc_now

if TYPE_CHECKING:
    from app.models.employee import Employee
    from app.models.project import Project
    from app.models.task import Task


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Deleting the task keeps the issue and only removes this link.
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    reporter_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="Medium")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
    )

    project: Mapped["Project"] = relationship(back_populates="issues")
    task: Mapped["Task | None"] = relationship(back_populates="issues")
    reporter: Mapped["Employee"] = relationship(foreign_keys=[reporter_id])
    assignee: Mapped["Employee | None"] = relationship(foreign_keys=[assignee_id])
    comments: Mapped[list["IssueComment"]] = relationship(
        cascade="all, delete-orphan", order_by="IssueComment.id"
    )
    # Newest first, like the task history.
    activities: Mapped[list["IssueActivity"]] = relationship(
        cascade="all, delete-orphan", order_by="IssueActivity.id.desc()"
    )

    @property
    def project_name(self) -> str:
        return self.project.name

    @property
    def is_archived(self) -> bool:
        return self.project.archived_at is not None

    @property
    def task_title(self) -> str | None:
        return self.task.title if self.task else None

    @property
    def reporter_name(self) -> str:
        return self.reporter.name

    @property
    def assignee_name(self) -> str | None:
        return self.assignee.name if self.assignee else None

    __table_args__ = (
        CheckConstraint(
            "severity IN ('Critical', 'High', 'Medium', 'Low')",
            name="ck_issues_severity",
        ),
        CheckConstraint(
            "status IN ('Open', 'In Progress', 'Resolved', 'Closed')",
            name="ck_issues_status",
        ),
    )


class IssueComment(Base):
    __tablename__ = "issue_comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    issue_id: Mapped[int] = mapped_column(
        ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now()
    )

    author: Mapped["Employee"] = relationship()

    @property
    def author_name(self) -> str:
        return self.author.name


class IssueActivity(Base):
    __tablename__ = "issue_activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    issue_id: Mapped[int] = mapped_column(
        ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    details: Mapped[str] = mapped_column(String(300), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now()
    )

    actor: Mapped["Employee"] = relationship()

    @property
    def actor_name(self) -> str:
        return self.actor.name
