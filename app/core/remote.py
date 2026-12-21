"""HTTP client base used when a domain is extracted into its own service."""
from functools import lru_cache
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppError, RemoteServiceError
from app.core.logging import request_id_ctx
from app.core.service_auth import SERVICE_HEADER, sign_service_token
from app.core.tracing import build_traceparent


@lru_cache
def _shared_http(base_url: str) -> httpx.Client:
    return httpx.Client(base_url=base_url, timeout=5.0)


class RemoteClient:
    def __init__(self, base_url: str, http: httpx.Client | None = None) -> None:
        self._http = http or _shared_http(base_url)

    def call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        allow_404: bool = False,
    ) -> Any:
        s = get_settings()
        headers = {
            SERVICE_HEADER: sign_service_token(s.service_name, s.service_secret),
            "traceparent": build_traceparent(),
        }
        if rid := request_id_ctx.get():
            headers["X-Request-ID"] = rid
        try:
            r = self._http.request(method, path, params=params, json=json, headers=headers)
        except httpx.HTTPError as exc:
            raise RemoteServiceError("Remote service unreachable") from exc
        if r.status_code == 404 and allow_404:
            return None
        try:
            body = r.json()
        except ValueError:
            body = None
        if r.status_code >= 400:
            err = (body or {}).get("error") or {}
            exc = AppError(err.get("message", "Remote call failed"), code=err.get("code", "remote_error"))
            exc.status_code = r.status_code if r.status_code < 500 and r.status_code not in (401, 403) else 502
            raise exc
        return (body or {}).get("data")
