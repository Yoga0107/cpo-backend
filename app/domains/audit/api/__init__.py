from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.core.service_auth import require_service
from app.domains.audit.schemas import AuditEvent
from app.domains.audit.service import AuditService

# No public router: reading audit logs needs a permission policy. TODO(decision): add a read API.
internal_router = APIRouter(prefix="/audit", tags=["audit-internal"])


@internal_router.post("/events", status_code=201, response_model=ApiResponse[dict])
def record_event(
    event: AuditEvent, db: Session = Depends(get_db), _service: str = Depends(require_service())
):
    AuditService(db).record(event)
    db.commit()
    return ok({"recorded": True})
