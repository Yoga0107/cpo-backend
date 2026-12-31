from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.domains.auth.interface import Principal, get_current_principal
from app.domains.module_registry.schemas import (
    ModuleCreate, ModuleRead, ModuleReviewItem, ModuleUpdate,
)
from app.domains.module_registry.service import ModuleRegistryService
from app.domains.rbac.interface import require_permission

router = APIRouter(prefix="/modules", tags=["module-registry"])
_manage = require_permission("module_registry.manage")


@router.get("/review", response_model=ApiResponse[list[ModuleReviewItem]])
def review(
    plant_id: str | None = None,
    include_upcoming: bool = False,
    principal: Principal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    return ok(ModuleRegistryService(db).review(principal.user_id, plant_id, include_upcoming))


@router.get("", response_model=ApiResponse[list[ModuleRead]])
def list_modules(_: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(ModuleRegistryService(db).list_modules())


@router.post("", status_code=201, response_model=ApiResponse[ModuleRead])
def create_module(data: ModuleCreate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = ModuleRegistryService(db).create(data, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.patch("/{key}", response_model=ApiResponse[ModuleRead])
def update_module(key: str, data: ModuleUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = ModuleRegistryService(db).update(key, data, actor_id=p.user_id)
    db.commit()
    return ok(result)
