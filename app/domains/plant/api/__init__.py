from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import ApiResponse, ok
from app.domains.auth.interface import Principal, get_current_principal
from app.domains.plant.schemas import PlantCreate, PlantDTO, PlantUpdate
from app.domains.plant.service import PlantService
from app.domains.rbac.interface import get_rbac, require_permission

router = APIRouter(prefix="/plants", tags=["plant"])
_manage = require_permission("plant.manage")


@router.get("/me", response_model=ApiResponse[list[PlantDTO]])
def my_plants(principal: Principal = Depends(get_current_principal), db: Session = Depends(get_db)):
    ids = get_rbac(db).get_user_plants(principal.user_id)
    return ok(PlantService(db).list_plants(ids, active_only=True))


@router.get("", response_model=ApiResponse[list[PlantDTO]])
def list_plants(_: Principal = Depends(_manage), db: Session = Depends(get_db)):
    return ok(PlantService(db).list_plants())


@router.post("", status_code=201, response_model=ApiResponse[PlantDTO])
def create_plant(data: PlantCreate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = PlantService(db).create(data, actor_id=p.user_id)
    db.commit()
    return ok(result)


@router.patch("/{plant_id}", response_model=ApiResponse[PlantDTO])
def update_plant(plant_id: str, data: PlantUpdate, p: Principal = Depends(_manage), db: Session = Depends(get_db)):
    result = PlantService(db).update(plant_id, data, actor_id=p.user_id)
    db.commit()
    return ok(result)
