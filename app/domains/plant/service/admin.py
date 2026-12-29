from typing import Literal

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.domains.identity.interface import get_identity
from app.domains.plant.schemas import PlantAdminRead, PlantMemberRead
from app.domains.plant.service import PlantService
from app.domains.rbac.interface import get_rbac

StatusFilter = Literal["all", "active", "inactive"]


class PlantAdminService:
    def __init__(self, session: Session) -> None:
        self._plants = PlantService(session)
        self._rbac = get_rbac(session)
        self._identity = get_identity(session)

    def list_plants(self, q: str | None = None, status: StatusFilter = "all") -> list[PlantAdminRead]:
        plants = self._plants.list_plants()
        needle = (q or "").strip().lower()
        if needle:
            plants = [p for p in plants if needle in p.code.lower() or needle in p.name.lower()]
        if status != "all":
            plants = [p for p in plants if p.is_active == (status == "active")]
        counts = self._rbac.count_plant_members([p.id for p in plants])
        return [PlantAdminRead(**p.model_dump(), member_count=counts.get(p.id, 0)) for p in plants]

    def get_plant(self, plant_id: str) -> PlantAdminRead:
        plant = self._plants.get_plant(plant_id)
        if not plant:
            raise NotFoundError("Plant not found")
        count = self._rbac.count_plant_members([plant.id]).get(plant.id, 0)
        return PlantAdminRead(**plant.model_dump(), member_count=count)

    def members(self, plant_id: str) -> list[PlantMemberRead]:
        plant = self._plants.get_plant(plant_id)
        if not plant:
            raise NotFoundError("Plant not found")
        access = self._rbac.get_plant_access(plant.id)
        users = self._identity.get_users(list(access))
        return [PlantMemberRead(user=u, modules=access[u.id]) for u in users]
