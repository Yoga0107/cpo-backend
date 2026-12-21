from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domains.auth.models import Credential, PasswordResetRequest, UserSession


class AuthRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def get_credential(self, user_id: str) -> Credential | None:
        return self._s.get(Credential, user_id)

    def set_credential(self, user_id: str, password_hash: str) -> None:
        cred = self.get_credential(user_id)
        if cred:
            cred.password_hash = password_hash
        else:
            self._s.add(Credential(user_id=user_id, password_hash=password_hash))
        self._s.flush()

    def add_session(self, row: UserSession) -> UserSession:
        self._s.add(row)
        self._s.flush()
        return row

    def get_session_by_hash(self, token_hash: str) -> UserSession | None:
        return self._s.scalars(select(UserSession).where(UserSession.token_hash == token_hash)).first()

    def add_reset_request(self, row: PasswordResetRequest) -> None:
        self._s.add(row)
        self._s.flush()


__all__ = ["AuthRepository"]
