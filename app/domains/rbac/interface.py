"""Public contract of the RBAC domain. Other domains import ONLY from here."""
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

__all__ = ["RbacInterface", "get_rbac", "require_permission", "bootstrap_admin"]


class RbacInterface(Protocol):
    def get_permissions(self, user_id: str) -> set[str]: ...
    def has_permission(self, user_id: str, code: str) -> bool: ...
    def has_module_access(self, user_id: str, module_key: str) -> bool: ...
    def filter_accessible_modules(self, user_id: str, module_keys: Iterable[str]) -> set[str]: ...


def get_rbac(session: Session) -> RbacInterface:
    url = get_settings().remote_rbac_url
    return RemoteRbacClient(url) if url else RbacService(session)


def require_permission(code: str) -> Callable[..., Principal]:
    """Backend enforcement dependency (never rely on frontend-only authorization)."""

    def dependency(
        principal: Principal = Depends(get_current_principal), db: Session = Depends(get_db)
    ) -> Principal:
        if not get_rbac(db).has_permission(principal.user_id, code):
            raise ForbiddenError("Missing permission", code="permission_denied", details={"required": code})
        return principal

    return dependency


def bootstrap_admin(session: Session, user_id: str) -> None:
    """Seed baseline permissions + admin role for a user (CLI use; caller commits)."""
    RbacService(session).bootstrap_admin(user_id)
