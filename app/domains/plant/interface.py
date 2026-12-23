from typing import Protocol

from sqlalchemy.orm import Session

from app.domains.plant.schemas import PlantDTO
from app.domains.plant.service import PlantService

__all__ = ["PlantDTO", "PlantInterface", "get_plants"]


class PlantInterface(Protocol):
    def get_plant(self, plant_id: str) -> PlantDTO | None: ...
    def list_plants(self, plant_ids: list[str] | None = None, active_only: bool = False) -> list[PlantDTO]: ...


def get_plants(session: Session) -> PlantInterface:
    return PlantService(session)
