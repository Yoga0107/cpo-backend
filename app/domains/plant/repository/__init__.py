import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.plant.models import Plant


class PlantRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, plant: Plant) -> Plant:
        self._s.add(plant)
        self._s.flush()
        return plant

    def get(self, plant_id: uuid.UUID) -> Plant | None:
        return self._s.get(Plant, plant_id)

    def get_by_code(self, code: str) -> Plant | None:
        return self._s.scalars(select(Plant).where(Plant.code == code)).first()

    def list(self, plant_ids: list[uuid.UUID] | None, active_only: bool) -> list[Plant]:
        stmt = select(Plant)
        if plant_ids is not None:
            stmt = stmt.where(Plant.id.in_(plant_ids))
        if active_only:
            stmt = stmt.where(Plant.is_active.is_(True))
        return list(self._s.scalars(stmt.order_by(Plant.code)))

    def flush(self) -> None:
        self._s.flush()


__all__ = ["PlantRepository"]
