from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, UnprocessableError
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.auth.interface import set_password
from app.domains.identity.interface import UserCreate, get_identity
from app.domains.module_registry.interface import get_registry
from app.domains.plant.interface import get_plants
from app.domains.rbac.interface import get_rbac
from app.domains.user_management.schemas import PlantAccess, UserAccessRead, UserCreateRequest


class UserManagementService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._identity = get_identity(session)
        self._rbac = get_rbac(session)
        self._plants = get_plants(session)
        self._registry = get_registry(session)
        self._audit = get_audit(session)

    def _validate(self, plants: list[PlantAccess]) -> dict[str, list[str]]:
        ids = [p.plant_id for p in plants]
        if len(set(ids)) != len(ids):
            raise UnprocessableError("Duplicate plant in assignment", code="duplicate_plant")
        active = {p.id for p in self._plants.list_plants(ids, active_only=True)}
        missing_plants = sorted(set(ids) - active)
        if missing_plants:
            raise NotFoundError("Unknown or inactive plants", code="plant_not_found", details=missing_plants)
        wanted = {m for p in plants for m in p.modules}
        missing_modules = sorted(wanted - self._registry.existing_keys(wanted))
        if missing_modules:
            raise NotFoundError("Unknown modules", code="module_not_found", details=missing_modules)
        global_modules = sorted(self._registry.global_keys(wanted))
        if global_modules:
            raise UnprocessableError(
                "Global modules cannot be granted per plant", code="module_not_plant_scoped", details=global_modules
            )
        return {p.plant_id: sorted(set(p.modules)) for p in plants}

    @staticmethod
    def _plants_read(access: dict[str, list[str]]) -> list[PlantAccess]:
        return [PlantAccess(plant_id=p, modules=m) for p, m in access.items()]

    def create_user(self, data: UserCreateRequest, actor_id: str | None = None) -> UserAccessRead:
        assignments = self._validate(data.plants)
        user = self._identity.create_user(
            UserCreate(email=data.email, username=data.username, full_name=data.full_name)
        )
        set_password(self._session, user.id, data.password)
        self._rbac.set_user_plant_access(user.id, assignments, actor_id)
        self._audit.record(AuditEvent(action="user_management.user_created", actor_id=actor_id,
                                      resource_type="user", resource_id=user.id,
                                      details={"plants": assignments}))
        return UserAccessRead(user=user, plants=self._plants_read(assignments))

    def get_user(self, user_id: str) -> UserAccessRead:
        user = self._identity.get_user(user_id)
        if not user:
            raise NotFoundError("User not found")
        return UserAccessRead(user=user, plants=self._plants_read(self._rbac.get_user_access([user.id])[user.id]))

    def list_users(self, after_id: str | None, limit: int) -> list[UserAccessRead]:
        users = self._identity.list_users(after_id=after_id, limit=limit)
        access = self._rbac.get_user_access([u.id for u in users])
        return [UserAccessRead(user=u, plants=self._plants_read(access.get(u.id, {}))) for u in users]

    def set_access(self, user_id: str, plants: list[PlantAccess], actor_id: str | None = None) -> UserAccessRead:
        if not self._identity.get_user(user_id):
            raise NotFoundError("User not found")
        assignments = self._validate(plants)
        self._rbac.set_user_plant_access(user_id, assignments, actor_id)
        return self.get_user(user_id)


__all__ = ["UserManagementService"]
