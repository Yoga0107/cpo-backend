import uuid
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.domains.identity.models import User


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, user: User) -> User:
        self._s.add(user)
        self._s.flush()
        return user

    def get(self, user_id: uuid.UUID) -> User | None:
        return self._s.get(User, user_id)

    def get_many(self, user_ids: list[uuid.UUID]) -> list[User]:
        if not user_ids:
            return []
        return list(self._s.scalars(select(User).where(User.id.in_(user_ids)).order_by(User.username)))

    def find_by_login(self, identifier: str) -> User | None:
        return self._s.scalars(
            select(User).where(or_(User.email == identifier, User.username == identifier))
        ).first()

    def list_updated(
        self, since: datetime | None, after_id: uuid.UUID | None, limit: int
    ) -> list[User]:
        stmt = select(User)
        if since is not None:
            stmt = stmt.where(User.updated_at >= since)
        if after_id is not None:
            stmt = stmt.where(User.id > after_id)
        return list(self._s.scalars(stmt.order_by(User.id).limit(limit)))


__all__ = ["IdentityRepository"]
