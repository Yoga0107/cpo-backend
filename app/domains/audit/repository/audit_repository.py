from sqlalchemy.orm import Session

from app.domains.audit.models import AuditLog


class AuditRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, log: AuditLog) -> AuditLog:
        self._session.add(log)
        self._session.flush()
        return log
