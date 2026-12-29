import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnprocessableError
from app.domains.identity.models import User
from app.domains.identity.repository import IdentityRepository
from app.domains.identity.schemas import UserCreate, UserDTO


def to_dto(u: User) -> UserDTO:
    return UserDTO(
        id=str(u.id),
        email=u.email,
        username=u.username,
        full_name=u.full_name,
        is_active=u.is_active,
        updated_at=u.updated_at,
    )


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None


class IdentityService:
    def __init__(self, session: Session) -> None:
        self._repo = IdentityRepository(session)

    def create_user(self, data: UserCreate) -> UserDTO:
        if self._repo.find_by_login(data.email) or self._repo.find_by_login(data.username):
            raise ConflictError("Email or username already in use", code="user_exists")
        return to_dto(self._repo.add(User(**data.model_dump())))

    def get_user(self, user_id: str) -> UserDTO | None:
        uid = _parse_uuid(user_id)
        user = self._repo.get(uid) if uid else None
        return to_dto(user) if user else None

    def get_users(self, user_ids: list[str]) -> list[UserDTO]:
        ids = [u for u in (_parse_uuid(i) for i in user_ids) if u is not None]
        return [to_dto(u) for u in self._repo.get_many(ids)]

    def find_by_login(self, identifier: str) -> UserDTO | None:
        user = self._repo.find_by_login(identifier.strip().lower())
        return to_dto(user) if user else None

    def list_users(
        self, *, updated_since: datetime | None = None, after_id: str | None = None, limit: int = 100
    ) -> list[UserDTO]:
        after = None
        if after_id:
            after = _parse_uuid(after_id)
            if after is None:
                raise UnprocessableError("Invalid after_id cursor")
        return [to_dto(u) for u in self._repo.list_updated(updated_since, after, limit)]


__all__ = ["IdentityService", "to_dto"]
