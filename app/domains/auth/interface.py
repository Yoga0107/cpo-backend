"""Public contract of the Auth domain. Other domains import ONLY from here.

TODO(decision): when Auth is extracted, other services need remote session validation
(e.g. POST /internal/v1/auth/validate or signed JWTs). Until then get_current_principal is local.
"""
from sqlalchemy.orm import Session

from app.domains.auth.dependencies import get_current_principal
from app.domains.auth.schemas import Principal
from app.domains.auth.service import AuthService

__all__ = ["Principal", "get_current_principal", "set_password"]


def set_password(session: Session, user_id: str, password: str) -> None:
    """Set/replace a user's local password (used by the CLI/bootstrap; caller commits)."""
    AuthService(session).set_password(user_id, password)
