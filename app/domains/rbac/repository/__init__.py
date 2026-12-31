import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.domains.rbac.models import (
    Permission, Role, RolePermission, UserPlant, UserPlantModule, UserRole,
)


class RbacRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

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

    def user_ids_with_role(self, role_id: uuid.UUID) -> list[str]:
        return list(self._s.scalars(select(UserRole.user_id).where(UserRole.role_id == role_id).order_by(UserRole.user_id)))

    def user_plant_ids(self, user_id: str) -> list[str]:
        stmt = select(UserPlant.plant_id).where(UserPlant.user_id == user_id).order_by(UserPlant.plant_id)
        return list(self._s.scalars(stmt))

    def is_member(self, user_id: str, plant_id: str) -> bool:
        return self._s.get(UserPlant, (user_id, plant_id)) is not None

    def user_module_keys(self, user_id: str, plant_id: str) -> list[str]:
        stmt = select(UserPlantModule.module_key).where(
            UserPlantModule.user_id == user_id, UserPlantModule.plant_id == plant_id
        )
        return list(self._s.scalars(stmt))

    def replace_user_plant_access(self, user_id: str, assignments: dict[str, list[str]]) -> None:
        self._s.execute(delete(UserPlantModule).where(UserPlantModule.user_id == user_id))
        self._s.execute(delete(UserPlant).where(UserPlant.user_id == user_id))
        self._s.add_all(UserPlant(user_id=user_id, plant_id=p) for p in assignments)
        self._s.add_all(
            UserPlantModule(user_id=user_id, plant_id=p, module_key=k)
            for p, keys in assignments.items()
            for k in keys
        )
        self._s.flush()

    def member_counts(self, plant_ids: list[str]) -> dict[str, int]:
        counts = {p: 0 for p in plant_ids}
        if not plant_ids:
            return counts
        stmt = (
            select(UserPlant.plant_id, func.count())
            .where(UserPlant.plant_id.in_(plant_ids))
            .group_by(UserPlant.plant_id)
        )
        for plant_id, total in self._s.execute(stmt):
            counts[plant_id] = total
        return counts

    def plant_access(self, plant_id: str) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {
            u: [] for u in self._s.scalars(select(UserPlant.user_id).where(UserPlant.plant_id == plant_id))
        }
        for user_id, key in self._s.execute(
            select(UserPlantModule.user_id, UserPlantModule.module_key).where(UserPlantModule.plant_id == plant_id)
        ):
            out.setdefault(user_id, []).append(key)
        return {u: sorted(k) for u, k in out.items()}

    def access_for_users(self, user_ids: list[str]) -> dict[str, dict[str, list[str]]]:
        out: dict[str, dict[str, list[str]]] = {u: {} for u in user_ids}
        for user_id, plant_id in self._s.execute(
            select(UserPlant.user_id, UserPlant.plant_id).where(UserPlant.user_id.in_(user_ids))
        ):
            out[user_id][plant_id] = []
        for user_id, plant_id, key in self._s.execute(
            select(UserPlantModule.user_id, UserPlantModule.plant_id, UserPlantModule.module_key)
            .where(UserPlantModule.user_id.in_(user_ids))
        ):
            out[user_id].setdefault(plant_id, []).append(key)
        return {u: {p: sorted(k) for p, k in sorted(plants.items())} for u, plants in out.items()}


__all__ = ["RbacRepository"]
