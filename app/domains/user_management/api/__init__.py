from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.domains.auth.interface import Principal
from app.domains.rbac.interface import require_permission
from app.domains.user_management.schemas import UserAccessRead, UserAccessUpdate, UserCreateRequest
from app.domains.user_management.service import UserManagementService

router = APIRouter(prefix="/user-management", tags=["user-management"])
_manage = require_permission("user_management.manage")


@router.post("/users", status_code=201, response_model=ApiResponse[UserAccessRead])
def create_user(data: UserCreateRequest, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = UserManagementService(db).create_user(data, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.get("/users", response_model=ApiResponse[list[UserAccessRead]])
def list_users(
    after_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    _: Principal = Depends(_manage),
    db: Session = Depends(get_db),
):
    return ok(UserManagementService(db).list_users(after_id, limit))


@router.get("/users/{user_id}", response_model=ApiResponse[UserAccessRead])
def get_user(user_id: str, _: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(UserManagementService(db).get_user(user_id))


@router.put("/users/{user_id}/access", response_model=ApiResponse[UserAccessRead])
def set_access(
    user_id: str, data: UserAccessUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)
):
    result = UserManagementService(db).set_access(user_id, data.plants, actor_id=p.user_id)
    db.commit()
    return ok(result)
