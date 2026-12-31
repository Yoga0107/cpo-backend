from collections.abc import Iterable

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnprocessableError
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.module_registry.models import Module
from app.domains.module_registry.repository import ModuleRepository
from app.domains.module_registry.schemas import (
    ModuleCreate, ModuleRead, ModuleReviewItem, ModuleUpdate,
)
from app.domains.plant.interface import get_plants
from app.domains.rbac.interface import get_rbac


def _read(m: Module) -> ModuleRead:
    return ModuleRead(key=m.key, scope=m.scope, name=m.name, description=m.description, entry_path=m.entry_path,
                      release_status=m.release_status, deploy_status=m.deploy_status)


class ModuleRegistryService:
    def __init__(self, session: Session) -> None:
        self._repo = ModuleRepository(session)
        self._audit = get_audit(session)
        self._rbac = get_rbac(session)
        self._plants = get_plants(session)

    def list_modules(self) -> list[ModuleRead]:
        return [_read(m) for m in self._repo.list_all()]

    def create(self, data: ModuleCreate, actor_id: str | None = None) -> ModuleRead:
        if self._repo.get_by_key(data.key):
            raise ConflictError("Module key already exists", code="module_exists")
        m = self._repo.add(Module(**data.model_dump()))
        self._audit.record(AuditEvent(action="module_registry.module_created", actor_id=actor_id,
                                      resource_type="module", resource_id=m.key))
        return _read(m)

    def update(self, key: str, data: ModuleUpdate, actor_id: str | None = None) -> ModuleRead:
        m = self._repo.get_by_key(key)
        if not m:
            raise NotFoundError("Module not found")
        changes = data.model_dump(exclude_unset=True)
        release = changes.get("release_status", m.release_status)
        deploy = changes.get("deploy_status", m.deploy_status)
        if deploy == "deployed" and release != "released":
            raise UnprocessableError("A module must be released before it is deployed",
                                     code="invalid_status")
        for field, value in changes.items():
            setattr(m, field, value)
        self._repo.flush()
        self._audit.record(AuditEvent(action="module_registry.module_updated", actor_id=actor_id,
                                      resource_type="module", resource_id=m.key, details=changes))
        return _read(m)

    def existing_keys(self, keys: Iterable[str]) -> set[str]:
        wanted = list(set(keys))
        return self._repo.keys_in(wanted) if wanted else set()

    def global_keys(self, keys: Iterable[str]) -> set[str]:
        wanted = list(set(keys))
        return self._repo.global_keys_in(wanted) if wanted else set()

    def review(
        self, user_id: str, plant_id: str | None = None, include_upcoming: bool = False
    ) -> list[ModuleReviewItem]:
        if plant_id is not None:
            plant = self._plants.get_plant(plant_id)
            if not plant or not plant.is_active:
                raise NotFoundError("Plant not found")
            if not self._rbac.is_member(user_id, plant_id):
                raise ForbiddenError("Not assigned to this plant", code="plant_forbidden")
        live = self._repo.list_visible()
        global_live = [m for m in live if m.scope == "global"]
        allowed = self._rbac.filter_accessible_modules(user_id, [m.key for m in global_live])
        if plant_id is not None:
            plant_live = [m for m in live if m.scope == "plant"]
            allowed |= self._rbac.filter_accessible_modules(user_id, [m.key for m in plant_live], plant_id)
        items = [ModuleReviewItem(key=m.key, name=m.name, description=m.description,
                                  entry_path=m.entry_path, scope=m.scope) for m in live if m.key in allowed]
        if include_upcoming:
            items += [
                ModuleReviewItem(
                    key=m.key, name=m.name, description=m.description, entry_path=None, scope=m.scope,
                    status="coming_soon" if m.release_status == "planned" else "in_development",
                )
                for m in self._repo.list_not_live()
            ]
        return items


__all__ = ["ModuleRegistryService"]
