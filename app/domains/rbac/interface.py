from collections.abc import Callable, Iterable
from typing import Protocol

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.exceptions import ForbiddenError
from app.domains.auth.interface import Principal, get_current_principal
from app.domains.rbac.client import RemoteRbacClient
from app.domains.rbac.service import RbacService

__all__ = [
    "RbacInterface", "get_rbac", "require_permission", "bootstrap_admin", "grant_role", "revoke_role", "role_member_ids",
]


class RbacInterface(Protocol):
    def get_permissions(self, user_id: str, plant_id: str | None = None) -> set[str]: ...
    def has_permission(self, user_id: str, code: str, plant_id: str | None = None) -> bool: ...
    def has_module_access(self, user_id: str, module_key: str, plant_id: str | None = None) -> bool: ...
    def filter_accessible_modules(
        self, user_id: str, module_keys: Iterable[str], plant_id: str | None = None
    ) -> set[str]: ...
    def get_user_plants(self, user_id: str) -> list[str]: ...
    def is_member(self, user_id: str, plant_id: str) -> bool: ...
    def set_user_plant_access(
        self, user_id: str, assignments: dict[str, list[str]], actor_id: str | None = None
    ) -> None: ...
    def get_user_access(self, user_ids: list[str]) -> dict[str, dict[str, list[str]]]: ...
    def count_plant_members(self, plant_ids: list[str]) -> dict[str, int]: ...
    def get_plant_access(self, plant_id: str) -> dict[str, list[str]]: ...


def get_rbac(session: Session) -> RbacInterface:
    url = get_settings().remote_rbac_url
    return RemoteRbacClient(url) if url else RbacService(session)


def require_permission(code: str) -> Callable[..., Principal]:

    def dependency(
        principal: Principal = Depends(get_current_principal), db: Session = Depends(get_db)
    ) -> Principal:
        if not get_rbac(db).has_permission(principal.user_id, code):
            raise ForbiddenError("Missing permission", code="permission_denied", details={"required": code})
        return principal

    return dependency


def bootstrap_admin(session: Session, user_id: str) -> None:
    RbacService(session).bootstrap_admin(user_id)


def grant_role(session: Session, user_id: str, role_name: str, actor_id: str | None = None) -> None:
    RbacService(session).grant_role(user_id, role_name, actor_id)


def revoke_role(session: Session, user_id: str, role_name: str, actor_id: str | None = None) -> None:
    RbacService(session).revoke_role(user_id, role_name, actor_id)


def role_member_ids(session: Session, role_name: str) -> list[str]:
    return RbacService(session).role_member_ids(role_name)
