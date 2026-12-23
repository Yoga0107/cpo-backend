import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.plant.models import Plant
from app.domains.plant.repository import PlantRepository
from app.domains.plant.schemas import PlantCreate, PlantDTO, PlantUpdate


def _uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None


def to_dto(p: Plant) -> PlantDTO:
    return PlantDTO(id=str(p.id), code=p.code, name=p.name, is_active=p.is_active)


class PlantService:
    def __init__(self, session: Session) -> None:
        self._repo = PlantRepository(session)
        self._audit = get_audit(session)

    def create(self, data: PlantCreate, actor_id: str | None = None) -> PlantDTO:
        if self._repo.get_by_code(data.code):
            raise ConflictError("Plant code already exists", code="plant_exists")
        plant = self._repo.add(Plant(**data.model_dump()))
        self._audit.record(AuditEvent(action="plant.created", actor_id=actor_id,
                                      resource_type="plant", resource_id=str(plant.id)))
        return to_dto(plant)

    def update(self, plant_id: str, data: PlantUpdate, actor_id: str | None = None) -> PlantDTO:
        uid = _uuid(plant_id)
        plant = self._repo.get(uid) if uid else None
        if not plant:
            raise NotFoundError("Plant not found")
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in changes.items():
            setattr(plant, field, value)
        self._repo.flush()
        self._audit.record(AuditEvent(action="plant.updated", actor_id=actor_id,
                                      resource_type="plant", resource_id=str(plant.id), details=changes))
        return to_dto(plant)

    def get_plant(self, plant_id: str) -> PlantDTO | None:
        uid = _uuid(plant_id)
        plant = self._repo.get(uid) if uid else None
        return to_dto(plant) if plant else None

    def list_plants(self, plant_ids: list[str] | None = None, active_only: bool = False) -> list[PlantDTO]:
        ids = None
        if plant_ids is not None:
            ids = [u for u in (_uuid(i) for i in plant_ids) if u is not None]
            if not ids:
                return []
        return [to_dto(p) for p in self._repo.list(ids, active_only)]


__all__ = ["PlantService", "to_dto"]
