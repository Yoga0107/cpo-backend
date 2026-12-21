"""Public contract of the Identity domain (user profile). Other domains import ONLY from here."""
from datetime import datetime
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domains.identity.client import RemoteIdentityClient
from app.domains.identity.schemas import UserCreate, UserDTO
from app.domains.identity.service import IdentityService

__all__ = ["IdentityInterface", "UserCreate", "UserDTO", "get_identity"]


class IdentityInterface(Protocol):
    def get_user(self, user_id: str) -> UserDTO | None: ...
    def find_by_login(self, identifier: str) -> UserDTO | None: ...
    def create_user(self, data: UserCreate) -> UserDTO: ...
    def list_users(
        self, *, updated_since: datetime | None = None, after_id: str | None = None, limit: int = 100
    ) -> list[UserDTO]: ...


def get_identity(session: Session) -> IdentityInterface:
    url = get_settings().remote_identity_url
    return RemoteIdentityClient(url) if url else IdentityService(session)
