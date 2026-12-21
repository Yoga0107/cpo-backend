"""Public contract of the Audit domain. Other domains import ONLY from here."""
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domains.audit.client import RemoteAuditClient
from app.domains.audit.schemas import AuditEvent
from app.domains.audit.service import AuditService

__all__ = ["AuditEvent", "AuditInterface", "get_audit"]


class AuditInterface(Protocol):
    def record(self, event: AuditEvent) -> None: ...


def get_audit(session: Session) -> AuditInterface:
    """Local implementation in the monolith; HTTP client once Audit is extracted."""
    url = get_settings().remote_audit_url
    return RemoteAuditClient(url) if url else AuditService(session)
