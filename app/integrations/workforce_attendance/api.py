"""REST sync API for the external Workforce Attendance app (Hard Rule 6).

The app pulls from CPO and upserts by `id` on its side (idempotent). It never reads the CPO DB.
Full sync: omit `updated_since`. Incremental: pass the last sync start time. Page with `after_id`
until `has_more` is false.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.core.service_auth import require_service
from app.domains.identity.interface import UserDTO, get_identity

router = APIRouter(prefix="/workforce-attendance", tags=["integration-workforce-attendance"])


class UserSyncPage(BaseModel):
    items: list[UserDTO]
    next_after_id: str | None
    has_more: bool


@router.get("/sync/users", response_model=ApiResponse[UserSyncPage])
def sync_users(
    updated_since: datetime | None = None,
    after_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _service: str = Depends(require_service("workforce_attendance")),
):
    rows = get_identity(db).list_users(updated_since=updated_since, after_id=after_id, limit=limit + 1)
    page = rows[:limit]
    return ok(UserSyncPage(items=page, next_after_id=page[-1].id if page else None, has_more=len(rows) > limit))
