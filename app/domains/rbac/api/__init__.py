from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.core.service_auth import require_service
from app.domains.auth.interface import Principal, get_current_principal
from app.domains.rbac.interface import require_permission
from app.domains.rbac.schemas import (
    PermissionCreate, PermissionRead, PlantAccessUpdate, PlantMemberCountQuery, RoleCreate, RolePermissionsUpdate, RoleRead,
    UserAccessQuery, UserRolesUpdate,
)
from app.domains.rbac.service import RbacService

router = APIRouter(prefix="/rbac", tags=["rbac"])
internal_router = APIRouter(prefix="/rbac", tags=["rbac-internal"])

_manage = require_permission("rbac.manage")


@router.get("/me/permissions", response_model=ApiResponse[dict])
def my_permissions(
    plant_id: str | None = None,
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    return ok({"permissions": sorted(RbacService(db).get_permissions(principal.user_id, plant_id))})


@router.get("/permissions", response_model=ApiResponse[list[PermissionRead]])
def list_permissions(_: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(RbacService(db).list_permissions())


@router.post("/permissions", status_code=201, response_model=ApiResponse[PermissionRead])
def create_permission(data: PermissionCreate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = RbacService(db).create_permission(data, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.get("/roles", response_model=ApiResponse[list[RoleRead]])
def list_roles(_: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(RbacService(db).list_roles())


@router.post("/roles", status_code=201, response_model=ApiResponse[RoleRead])
def create_role(data: RoleCreate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = RbacService(db).create_role(data, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.put("/roles/{role_id}/permissions", response_model=ApiResponse[RoleRead])
def set_role_permissions(
    role_id: str, data: RolePermissionsUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)
):
    result = RbacService(db).set_role_permissions(role_id, data.permission_codes, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.put("/users/{user_id}/roles", response_model=ApiResponse[dict])
def set_user_roles(
    user_id: str, data: UserRolesUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)
):
    role_ids = RbacService(db).assign_roles(user_id, data.role_ids, actor_id=p.user_id)
    db.commit()
    return ok({"user_id": user_id, "role_ids": role_ids})


@internal_router.get("/users/{user_id}/permissions", response_model=ApiResponse[dict])
def internal_permissions(
    user_id: str,
    plant_id: str | None = None,
    db: Session = Depends(get_db),
    _s: str = Depends(require_service()),
):
    return ok({"permissions": sorted(RbacService(db).get_permissions(user_id, plant_id))})


@internal_router.get("/users/{user_id}/plants", response_model=ApiResponse[dict])
def internal_plants(user_id: str, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    return ok({"plant_ids": RbacService(db).get_user_plants(user_id)})


@internal_router.put("/users/{user_id}/plant-access", response_model=ApiResponse[dict])
def internal_set_plant_access(
    user_id: str, data: PlantAccessUpdate, db: Session = Depends(get_db), _s: str = Depends(require_service())
):
    RbacService(db).set_user_plant_access(user_id, data.assignments, actor_id=data.actor_id)
    db.commit()
    return ok({"updated": True})


@internal_router.post("/users/access", response_model=ApiResponse[dict])
def internal_access(data: UserAccessQuery, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    return ok({"access": RbacService(db).get_user_access(data.user_ids)})


@internal_router.post("/plants/member-counts", response_model=ApiResponse[dict])
def internal_member_counts(
    data: PlantMemberCountQuery, db: Session = Depends(get_db), _s: str = Depends(require_service())
):
    return ok({"counts": RbacService(db).count_plant_members(data.plant_ids)})


@internal_router.get("/plants/{plant_id}/access", response_model=ApiResponse[dict])
def internal_plant_access(plant_id: str, db: Session = Depends(get_db), _s: str = Depends(require_service())):
    return ok({"access": RbacService(db).get_plant_access(plant_id)})
