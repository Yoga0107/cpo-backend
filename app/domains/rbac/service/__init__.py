import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.identity.interface import get_identity
from app.domains.rbac.derived import PermissionDerivations
from app.domains.rbac.models import Permission, Role
from app.domains.rbac.repository import RbacRepository
from app.domains.rbac.schemas import PermissionCreate, PermissionRead, RoleCreate, RoleRead

DEFAULT_PERMISSIONS = {
    "rbac.manage": "Manage roles, permissions and role assignments",
    "module_registry.manage": "Manage the module registry",
    "oee.access": "Open the OEE module",
    "productivity.access": "Open the Productivity module",
    "ipmans.access": "Open the IPMANS module",
    "plant_management.access": "Open the Plant Management module",
    "user_management.manage": "Manage users, plant assignments and module access",
}
ADMIN_ROLE = "admin"
RESTRICTED_PERMISSIONS = {"plant_management.access"}
PLANT_MANAGEMENT_ROLE = "plant-management"


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        raise NotFoundError(f"{what} not found") from None


def _perm_dto(p: Permission) -> PermissionRead:
    return PermissionRead(id=str(p.id), code=p.code, description=p.description)


class RbacService(PermissionDerivations):
    def __init__(self, session: Session) -> None:
        self._repo = RbacRepository(session)
        self._identity = get_identity(session)
        self._audit = get_audit(session)

    def get_permissions(self, user_id: str, plant_id: str | None = None) -> set[str]:
        perms = set(self._repo.user_permission_codes(user_id))
        if plant_id and self._repo.is_member(user_id, plant_id):
            perms |= {self.module_permission(k) for k in self._repo.user_module_keys(user_id, plant_id)}
        return perms

    def get_user_plants(self, user_id: str) -> list[str]:
        return self._repo.user_plant_ids(user_id)

    def is_member(self, user_id: str, plant_id: str) -> bool:
        return self._repo.is_member(user_id, plant_id)

    def count_plant_members(self, plant_ids: list[str]) -> dict[str, int]:
        return self._repo.member_counts(plant_ids)

    def get_plant_access(self, plant_id: str) -> dict[str, list[str]]:
        return self._repo.plant_access(plant_id)

    def get_user_access(self, user_ids: list[str]) -> dict[str, dict[str, list[str]]]:
        return self._repo.access_for_users(user_ids)

    def list_permissions(self) -> list[PermissionRead]:
        return [_perm_dto(p) for p in self._repo.list_permissions()]

    def list_roles(self) -> list[RoleRead]:
        codes = self._repo.role_permission_codes()
        return [
            RoleRead(
                id=str(r.id), name=r.name, description=r.description, is_system=r.is_system,
                permissions=sorted(codes.get(r.id, [])),
            )
            for r in self._repo.list_roles()
        ]

    def _role_dto(self, role_id: uuid.UUID) -> RoleRead:
        return next(r for r in self.list_roles() if r.id == str(role_id))

    def create_permission(self, data: PermissionCreate, actor_id: str | None = None) -> PermissionRead:
        if self._repo.get_permission_by_code(data.code):
            raise ConflictError("Permission already exists", code="permission_exists")
        perm = self._repo.add_permission(Permission(**data.model_dump()))
        self._audit.record(AuditEvent(action="rbac.permission_created", actor_id=actor_id,
                                      resource_type="permission", resource_id=str(perm.id),
                                      details={"code": perm.code}))
        return _perm_dto(perm)

    def create_role(self, data: RoleCreate, actor_id: str | None = None) -> RoleRead:
        if self._repo.get_role_by_name(data.name):
            raise ConflictError("Role already exists", code="role_exists")
        role = self._repo.add_role(Role(**data.model_dump()))
        self._audit.record(AuditEvent(action="rbac.role_created", actor_id=actor_id,
                                      resource_type="role", resource_id=str(role.id)))
        return self._role_dto(role.id)

    def set_role_permissions(self, role_id: str, codes: list[str], actor_id: str | None = None) -> RoleRead:
        role = self._repo.get_role(_uuid(role_id, "Role"))
        if not role:
            raise NotFoundError("Role not found")
        wanted = sorted(set(codes))
        perms = self._repo.get_permissions_by_codes(wanted)
        missing = set(wanted) - {p.code for p in perms}
        if missing:
            raise NotFoundError("Unknown permission codes", code="permission_not_found",
                                details=sorted(missing))
        self._repo.set_role_permissions(role.id, [p.id for p in perms])
        self._audit.record(AuditEvent(action="rbac.role_permissions_set", actor_id=actor_id,
                                      resource_type="role", resource_id=str(role.id),
                                      details={"permissions": wanted}))
        return self._role_dto(role.id)

    def assign_roles(self, user_id: str, role_ids: list[str], actor_id: str | None = None) -> list[str]:
        if not self._identity.get_user(user_id):
            raise NotFoundError("User not found")
        ids = list({_uuid(r, "Role") for r in role_ids})
        if len(self._repo.get_roles(ids)) != len(ids):
            raise NotFoundError("One or more roles not found", code="role_not_found")
        self._repo.set_user_roles(user_id, ids)
        self._audit.record(AuditEvent(action="rbac.user_roles_set", actor_id=actor_id,
                                      resource_type="user", resource_id=user_id,
                                      details={"role_ids": sorted(str(i) for i in ids)}))
        return sorted(str(i) for i in ids)

    def set_user_plant_access(
        self, user_id: str, assignments: dict[str, list[str]], actor_id: str | None = None
    ) -> None:
        normalized = {p: sorted(set(keys)) for p, keys in assignments.items()}
        self._repo.replace_user_plant_access(user_id, normalized)
        self._audit.record(AuditEvent(action="rbac.user_plant_access_set", actor_id=actor_id,
                                      resource_type="user", resource_id=user_id,
                                      details={"assignments": normalized}))

    def _ensure_plant_management_role(self) -> None:
        perm = self._repo.get_permission_by_code("plant_management.access")
        role = self._repo.get_role_by_name(PLANT_MANAGEMENT_ROLE) or self._repo.add_role(
            Role(name=PLANT_MANAGEMENT_ROLE, description="Access to the Plant Management module", is_system=True)
        )
        current = {p.id for p in self._repo.get_permissions_by_codes(self._repo.role_permission_codes().get(role.id, []))}
        self._repo.set_role_permissions(role.id, [*current, perm.id] if perm.id not in current else list(current))

    def grant_role(self, user_id: str, role_name: str, actor_id: str | None = None) -> None:
        if not self._identity.get_user(user_id):
            raise NotFoundError("User not found")
        role = self._repo.get_role_by_name(role_name)
        if not role:
            raise NotFoundError("Role not found", code="role_not_found")
        current = self._repo.user_role_ids(user_id)
        if role.id not in current:
            self._repo.set_user_roles(user_id, [*current, role.id])
        self._audit.record(AuditEvent(action="rbac.role_granted", actor_id=actor_id, resource_type="user",
                                      resource_id=user_id, details={"role": role_name}))

    def revoke_role(self, user_id: str, role_name: str, actor_id: str | None = None) -> None:
        role = self._repo.get_role_by_name(role_name)
        if not role:
            raise NotFoundError("Role not found", code="role_not_found")
        self._repo.set_user_roles(user_id, [r for r in self._repo.user_role_ids(user_id) if r != role.id])
        self._audit.record(AuditEvent(action="rbac.role_revoked", actor_id=actor_id, resource_type="user",
                                      resource_id=user_id, details={"role": role_name}))

    def role_member_ids(self, role_name: str) -> list[str]:
        role = self._repo.get_role_by_name(role_name)
        if not role:
            raise NotFoundError("Role not found", code="role_not_found")
        return self._repo.user_ids_with_role(role.id)

    def bootstrap_admin(self, user_id: str) -> None:
        if not self._identity.get_user(user_id):
            raise NotFoundError("User not found")
        for code, description in DEFAULT_PERMISSIONS.items():
            if not self._repo.get_permission_by_code(code):
                self._repo.add_permission(Permission(code=code, description=description))
        role = self._repo.get_role_by_name(ADMIN_ROLE) or self._repo.add_role(
            Role(name=ADMIN_ROLE, description="Full access", is_system=True)
        )
        self._repo.set_role_permissions(
            role.id, [p.id for p in self._repo.list_permissions() if p.code not in RESTRICTED_PERMISSIONS]
        )
        self._ensure_plant_management_role()
        current = self._repo.user_role_ids(user_id)
        if role.id not in current:
            self._repo.set_user_roles(user_id, [*current, role.id])
        self._audit.record(AuditEvent(action="rbac.bootstrap_admin", resource_type="user", resource_id=user_id))


__all__ = ["RbacService", "DEFAULT_PERMISSIONS"]
