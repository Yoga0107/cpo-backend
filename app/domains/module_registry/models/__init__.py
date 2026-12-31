import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import make_domain_base
from app.core.time import utcnow

Base = make_domain_base("module_registry")

RELEASE_STATUSES = ("planned", "in_development", "released")
DEPLOY_STATUSES = ("not_deployed", "deployed")


class Module(Base):
    """Registry entry. Stores status only; permission rules live in RBAC (Hard Rule 5)."""

    __tablename__ = "modules"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    key: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    release_status: Mapped[str] = mapped_column(String(16), nullable=False, default="planned")
    deploy_status: Mapped[str] = mapped_column(String(16), nullable=False, default="not_deployed")
    scope: Mapped[str] = mapped_column(String(8), nullable=False, default="plant")
    entry_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "release_status IN ('planned','in_development','released')", name="release_status_valid"
        ),
        CheckConstraint("deploy_status IN ('not_deployed','deployed')", name="deploy_status_valid"),
        CheckConstraint("scope IN ('plant','global')", name="scope_valid"),
    )


__all__ = ["Base", "Module", "RELEASE_STATUSES", "DEPLOY_STATUSES"]
