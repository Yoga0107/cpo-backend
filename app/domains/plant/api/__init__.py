from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.domains.auth.interface import Principal, get_current_principal
from app.domains.plant.schemas import PlantAdminRead, PlantCreate, PlantDTO, PlantMemberRead, PlantUpdate
from app.domains.plant.service import PlantService
from app.domains.plant.service.admin import PlantAdminService
from app.domains.rbac.interface import get_rbac, require_permission

router = APIRouter(prefix="/plants", tags=["plant"])
_manage = require_permission("plant_management.access")


@router.get("/me", response_model=ApiResponse[list[PlantDTO]])
def my_plants(principal: Principal = Depends(get_current_principal), db: Session = Depends(get_db)):
    ids = get_rbac(db).get_user_plants(principal.user_id)
    return ok(PlantService(db).list_plants(ids, active_only=True))


@router.get("", response_model=ApiResponse[list[PlantAdminRead]])
def list_plants(
    q: str | None = None,
    status: Literal["all", "active", "inactive"] = "all",
    _: Principal = Depends(_manage),
    db: Session = Depends(get_db),
):
    return ok(PlantAdminService(db).list_plants(q, status))


@router.post("", status_code=201, response_model=ApiResponse[PlantAdminRead])
def create_plant(data: PlantCreate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    created = PlantService(db).create(data, actor_id=p.user_id)
    db.commit()
    return ok(PlantAdminService(db).get_plant(created.id))


@router.get("/{plant_id}", response_model=ApiResponse[PlantAdminRead])
def get_plant(plant_id: str, _: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(PlantAdminService(db).get_plant(plant_id))


@router.patch("/{plant_id}", response_model=ApiResponse[PlantAdminRead])
def update_plant(plant_id: str, data: PlantUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    PlantService(db).update(plant_id, data, actor_id=p.user_id)
    db.commit()
    return ok(PlantAdminService(db).get_plant(plant_id))


@router.get("/{plant_id}/members", response_model=ApiResponse[list[PlantMemberRead]])
def plant_members(plant_id: str, _: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(PlantAdminService(db).members(plant_id))
