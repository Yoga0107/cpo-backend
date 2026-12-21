from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, UnprocessableError
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.module_registry.models import Module
from app.domains.module_registry.repository import ModuleRepository
from app.domains.module_registry.schemas import (
    ModuleCreate, ModuleRead, ModuleReviewItem, ModuleUpdate,
)
from app.domains.rbac.interface import get_rbac


def _read(m: Module) -> ModuleRead:
    return ModuleRead(key=m.key, name=m.name, description=m.description, entry_path=m.entry_path,
                      release_status=m.release_status, deploy_status=m.deploy_status)


class ModuleRegistryService:
    def __init__(self, session: Session) -> None:
        self._repo = ModuleRepository(session)
        self._audit = get_audit(session)
        self._rbac = get_rbac(session)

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
        # ASSUMPTION: a module can only be deployed while released.
        if deploy == "deployed" and release != "released":
            raise UnprocessableError("A module must be released before it is deployed",
                                     code="invalid_status")
        for field, value in changes.items():
            setattr(m, field, value)
        self._repo.flush()
        self._audit.record(AuditEvent(action="module_registry.module_updated", actor_id=actor_id,
                                      resource_type="module", resource_id=m.key, details=changes))
        return _read(m)

    def review(self, user_id: str) -> list[ModuleReviewItem]:
        """Module Review displays, it does not decide: status comes from this registry,
        permission from RBAC. Only released + deployed modules the user may access."""
        visible = self._repo.list_visible()
        allowed = self._rbac.filter_accessible_modules(user_id, [m.key for m in visible])
        return [ModuleReviewItem(key=m.key, name=m.name, description=m.description,
                                 entry_path=m.entry_path) for m in visible if m.key in allowed]


__all__ = ["ModuleRegistryService"]
