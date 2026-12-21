from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, UnprocessableError
from app.core.time import as_utc, utcnow
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.auth.models import PasswordResetRequest, UserSession
from app.domains.auth.notifier import get_notifier
from app.domains.auth.providers import get_provider
from app.domains.auth.repository import AuthRepository
from app.domains.auth.schemas import Principal
from app.domains.auth.security import hash_password, hash_token, new_token
from app.domains.identity.interface import UserDTO, get_identity


@dataclass(frozen=True)
class LoginResult:
    token: str
    user: UserDTO
    expires_at: datetime


class AuthService:
    def __init__(self, session: Session) -> None:
        self._repo = AuthRepository(session)
        self._identity = get_identity(session)
        self._audit = get_audit(session)
        self._provider = get_provider(get_settings().auth_provider, self._identity, self._repo)

    def login(
        self,
        identifier: str,
        password: str,
        *,
        remember_me: bool = False,
        user_agent: str | None = None,
        ip: str | None = None,
    ) -> LoginResult | None:
        """Returns None on bad credentials (audited). The caller must commit so the audit row
        survives the 401 that follows. TODO(decision): lockout / rate limiting."""
        s = get_settings()
        user_id = self._provider.authenticate(identifier, password)
        if user_id is None:
            self._audit.record(
                AuditEvent(action="auth.login", outcome="failure", details={"identifier": identifier[:128]})
            )
            return None
        user = self._identity.get_user(user_id)
        ttl = timedelta(days=s.remember_me_ttl_days) if remember_me else timedelta(minutes=s.session_ttl_minutes)
        token, expires_at = new_token(), utcnow() + ttl
        self._repo.add_session(
            UserSession(
                user_id=user_id,
                token_hash=hash_token(token),
                expires_at=expires_at,
                remember_me=remember_me,
                user_agent=(user_agent or "")[:255] or None,
                ip=ip,
            )
        )
        self._audit.record(AuditEvent(action="auth.login", actor_id=user_id))
        return LoginResult(token=token, user=user, expires_at=expires_at)

    def validate(self, token: str) -> Principal | None:
        row = self._repo.get_session_by_hash(hash_token(token))
        if not row or row.revoked_at is not None or as_utc(row.expires_at) <= utcnow():
            return None
        user = self._identity.get_user(row.user_id)
        if not user or not user.is_active:
            return None
        return Principal(user_id=row.user_id, session_id=str(row.id))

    def logout(self, token: str) -> None:
        row = self._repo.get_session_by_hash(hash_token(token))
        if row and row.revoked_at is None:
            row.revoked_at = utcnow()
            self._audit.record(AuditEvent(action="auth.logout", actor_id=row.user_id))

    def me(self, user_id: str) -> UserDTO:
        user = self._identity.get_user(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    def forgot_password(self, identifier: str) -> None:
        """Always succeeds from the caller's view (no user enumeration)."""
        user = self._identity.find_by_login(identifier)
        if not user or not user.is_active:
            return
        token = new_token()
        self._repo.add_reset_request(
            PasswordResetRequest(
                user_id=user.id,
                token_hash=hash_token(token),
                expires_at=utcnow() + timedelta(minutes=get_settings().password_reset_ttl_minutes),
            )
        )
        get_notifier().send(email=user.email, token=token)
        self._audit.record(AuditEvent(action="auth.password_forgot", actor_id=user.id))

    def set_password(self, user_id: str, password: str) -> None:
        minimum = get_settings().password_min_length
        if len(password) < minimum:
            raise UnprocessableError(f"Password must be at least {minimum} characters", code="weak_password")
        if not self._identity.get_user(user_id):
            raise NotFoundError("User not found")
        self._repo.set_credential(user_id, hash_password(password))
        self._audit.record(AuditEvent(action="auth.password_set", actor_id=user_id))


__all__ = ["AuthService", "LoginResult"]
