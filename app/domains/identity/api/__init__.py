from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.exceptions import NotFoundError
from app.core.response import ApiResponse, ok
from app.core.service_auth import require_service
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.identity.schemas import UserBatchQuery, UserCreate, UserDTO
from app.domains.identity.service import IdentityService

internal_router = APIRouter(prefix="/identity", tags=["identity-internal"])


@internal_router.get("/users/lookup", response_model=ApiResponse[UserDTO])
def lookup(login: str, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    user = IdentityService(db).find_by_login(login)
    if not user:
        raise NotFoundError("User not found")
    return ok(user)


@internal_router.post("/users/batch", response_model=ApiResponse[list[UserDTO]])
def batch_users(data: UserBatchQuery, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    return ok(IdentityService(db).get_users(data.user_ids))


@internal_router.get("/users/{user_id}", response_model=ApiResponse[UserDTO])
def get_user(user_id: str, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    user = IdentityService(db).get_user(user_id)
    if not user:
        raise NotFoundError("User not found")
    return ok(user)


@internal_router.get("/users", response_model=ApiResponse[list[UserDTO]])
def list_users(
    updated_since: datetime | None = None,
    after_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _s: str = Depends(require_service()),
):
    return ok(
        IdentityService(db).list_users(updated_since=updated_since, after_id=after_id, limit=limit)
    )


@internal_router.post("/users", status_code=201, response_model=ApiResponse[UserDTO])
def create_user(data: UserCreate, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    user = IdentityService(db).create_user(data)
    get_audit(db).record(AuditEvent(action="identity.user_created", resource_type="user", resource_id=user.id))
    db.commit()
    return ok(user)
