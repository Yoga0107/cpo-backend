import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.domains.rbac.models import Permission, Role, RolePermission, UserRole


class RbacRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    # permissions
    def add_permission(self, p: Permission) -> Permission:
        self._s.add(p)
        self._s.flush()
        return p

    def get_permission_by_code(self, code: str) -> Permission | None:
        return self._s.scalars(select(Permission).where(Permission.code == code)).first()

    def get_permissions_by_codes(self, codes: list[str]) -> list[Permission]:
        return list(self._s.scalars(select(Permission).where(Permission.code.in_(codes))))

    def list_permissions(self) -> list[Permission]:
        return list(self._s.scalars(select(Permission).order_by(Permission.code)))

    # roles
    def add_role(self, r: Role) -> Role:
        self._s.add(r)
        self._s.flush()
        return r

    def get_role(self, role_id: uuid.UUID) -> Role | None:
        return self._s.get(Role, role_id)

    def get_role_by_name(self, name: str) -> Role | None:
        return self._s.scalars(select(Role).where(Role.name == name)).first()

    def get_roles(self, role_ids: list[uuid.UUID]) -> list[Role]:
        return list(self._s.scalars(select(Role).where(Role.id.in_(role_ids))))

    def list_roles(self) -> list[Role]:
        return list(self._s.scalars(select(Role).order_by(Role.name)))

    def role_permission_codes(self) -> dict[uuid.UUID, list[str]]:
        rows = self._s.execute(
            select(RolePermission.role_id, Permission.code).join(
                Permission, Permission.id == RolePermission.permission_id
            )
        )
        out: dict[uuid.UUID, list[str]] = {}
        for role_id, code in rows:
            out.setdefault(role_id, []).append(code)
        return out

    def set_role_permissions(self, role_id: uuid.UUID, permission_ids: list[uuid.UUID]) -> None:
        self._s.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
        self._s.add_all(RolePermission(role_id=role_id, permission_id=pid) for pid in permission_ids)
        self._s.flush()

    # user <-> role
    def user_role_ids(self, user_id: str) -> list[uuid.UUID]:
        return list(self._s.scalars(select(UserRole.role_id).where(UserRole.user_id == user_id)))

    def set_user_roles(self, user_id: str, role_ids: list[uuid.UUID]) -> None:
        self._s.execute(delete(UserRole).where(UserRole.user_id == user_id))
        self._s.add_all(UserRole(user_id=user_id, role_id=rid) for rid in role_ids)
        self._s.flush()

    def user_permission_codes(self, user_id: str) -> list[str]:
        stmt = (
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id)
            .distinct()
        )
        return list(self._s.scalars(stmt))


__all__ = ["RbacRepository"]
