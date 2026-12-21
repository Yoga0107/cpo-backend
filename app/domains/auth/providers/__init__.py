"""Authentication provider abstraction (local password now, SSO-ready)."""
from typing import Protocol

from app.domains.auth.repository import AuthRepository
from app.domains.auth.security import burn_verify, hash_password, needs_rehash, verify_password
from app.domains.identity.interface import IdentityInterface


class AuthProvider(Protocol):
    name: str

    def authenticate(self, identifier: str, secret: str) -> str | None:
        """Return the CPO user_id on success, else None."""


class SSOProvider(Protocol):
    """Contract for a future OIDC/SAML provider. TODO(decision): choose protocol + IdP.
    complete() must map the external identity to a CPO user_id via the Identity interface."""

    name: str

    def authorization_url(self, state: str, redirect_uri: str) -> str: ...
    def complete(self, params: dict[str, str]) -> str | None: ...


class LocalPasswordProvider:
    name = "local"

    def __init__(self, identity: IdentityInterface, repo: AuthRepository) -> None:
        self._identity, self._repo = identity, repo

    def authenticate(self, identifier: str, secret: str) -> str | None:
        user = self._identity.find_by_login(identifier)
        cred = self._repo.get_credential(user.id) if user and user.is_active else None
        if not cred:
            burn_verify(secret)
            return None
        if not verify_password(cred.password_hash, secret):
            return None
        if needs_rehash(cred.password_hash):
            self._repo.set_credential(user.id, hash_password(secret))
        return user.id


def get_provider(name: str, identity: IdentityInterface, repo: AuthRepository) -> AuthProvider:
    registry = {"local": lambda: LocalPasswordProvider(identity, repo)}
    if name not in registry:
        raise ValueError(f"Unknown auth provider: {name}")
    return registry[name]()


__all__ = ["AuthProvider", "SSOProvider", "LocalPasswordProvider", "get_provider"]
