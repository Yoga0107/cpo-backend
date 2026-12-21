from app.core.remote import RemoteClient
from app.domains.audit.schemas import AuditEvent


class RemoteAuditClient(RemoteClient):
    """Used when Audit runs as its own service. NOTE: not atomic with the caller's transaction."""

    def record(self, event: AuditEvent) -> None:
        self.call("POST", "/internal/v1/audit/events", json=event.model_dump(mode="json"))
