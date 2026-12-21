"""Service-to-service auth: short-lived HMAC token `service:timestamp:signature`.

ASSUMPTION: shared-secret HMAC (stdlib only, no new dependency). Replay inside the TTL window is
possible; TODO(decision): nonce cache or mTLS/JWT if stricter guarantees are needed.
"""
import hashlib
import hmac
import time

from fastapi import Header

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError

SERVICE_HEADER = "X-Service-Token"


def _sig(secret: str, service: str, ts: int) -> str:
    return hmac.new(secret.encode(), f"{service}:{ts}".encode(), hashlib.sha256).hexdigest()


def sign_service_token(service: str, secret: str, now: float | None = None) -> str:
    ts = int(time.time() if now is None else now)
    return f"{service}:{ts}:{_sig(secret, service, ts)}"


def verify_service_token(
    token: str, secrets_map: dict[str, str], ttl: int, now: float | None = None
) -> str:
    try:
        service, ts_raw, sig = token.split(":")
        ts = int(ts_raw)
    except ValueError:
        raise UnauthorizedError("Invalid service token") from None
    secret = secrets_map.get(service)
    current = time.time() if now is None else now
    if (
        not secret
        or abs(current - ts) > ttl
        or not hmac.compare_digest(sig, _sig(secret, service, ts))
    ):
        raise UnauthorizedError("Invalid service token")
    return service


def require_service(*allowed: str):
    """FastAPI dependency for internal endpoints. No args = any registered caller."""

    def dependency(token: str | None = Header(default=None, alias=SERVICE_HEADER)) -> str:
        if not token:
            raise UnauthorizedError("Service token required")
        s = get_settings()
        service = verify_service_token(token, s.service_secrets, s.service_token_ttl_seconds)
        if allowed and service not in allowed:
            raise ForbiddenError("Service not allowed for this endpoint")
        return service

    return dependency
