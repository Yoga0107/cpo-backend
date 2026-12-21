from sqlalchemy.orm import Session

from app.core.logging import redact, request_id_ctx
from app.domains.audit.models import AuditLog
from app.domains.audit.repository import AuditRepository
from app.domains.audit.schemas import AuditEvent


class AuditService:
    """ASSUMPTION: the service flushes only; the caller's request transaction commits,
    so an audit row is atomic with the action it describes."""

    def __init__(self, session: Session) -> None:
        self._repo = AuditRepository(session)

    def record(self, event: AuditEvent) -> None:
        self._repo.add(
            AuditLog(
                actor_id=event.actor_id,
                action=event.action,
                resource_type=event.resource_type,
                resource_id=event.resource_id,
                outcome=event.outcome,
                request_id=request_id_ctx.get(),
                details=redact(event.details) if event.details else None,
            )
        )
