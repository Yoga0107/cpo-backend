import importlib
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core import health, metrics
from app.core.config import get_settings
from app.core.domains import resolve_enabled
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx, trace_id_ctx
from app.core.response import fail
from app.core.tracing import new_trace_id, parse_traceparent

logger = logging.getLogger(__name__)


def route_label(scope: dict) -> str:
    """Route template with the full prefix (e.g. /api/v1/modules/{key}); bounded cardinality.
    Built from the real path because nested routers only expose their relative path."""
    if scope.get("route") is None:
        return "unmatched"
    path = scope["path"]
    for name, value in scope.get("path_params", {}).items():
        head, sep, tail = path.rpartition(str(value))
        path = f"{head}{{{name}}}{tail}" if sep else path
    return path


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)

    app = FastAPI(title=settings.app_name, debug=settings.debug)
    register_exception_handlers(app)

    @app.middleware("http")
    async def observability(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        trace = parse_traceparent(request.headers.get("traceparent", "")) or new_trace_id()
        rid_token, trace_token = request_id_ctx.set(rid), trace_id_ctx.set(trace)
        start = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:  # noqa: BLE001
                logger.exception("Unhandled error")
                response = JSONResponse(
                    status_code=500,
                    content=fail("internal_error", "Internal server error").model_dump(mode="json"),
                )
        finally:
            request_id_ctx.reset(rid_token)
            trace_id_ctx.reset(trace_token)
        metrics.metrics.observe(
            request.method,
            route_label(request.scope),
            response.status_code,
            time.perf_counter() - start,
        )
        response.headers["X-Request-ID"] = rid
        response.headers["X-Trace-ID"] = trace
        return response

    app.include_router(health.router, prefix=settings.api_v1_prefix)
    if settings.metrics_enabled:
        app.include_router(metrics.router)

    # Mount only the domains this process serves (monolith: all; split service: a subset).
    domains, integrations = resolve_enabled(settings.enabled_domains)
    for name in domains:
        module = importlib.import_module(f"app.domains.{name}.api")
        if getattr(module, "router", None):
            app.include_router(module.router, prefix=settings.api_v1_prefix)
        if getattr(module, "internal_router", None):
            app.include_router(module.internal_router, prefix="/internal/v1")
    if integrations:
        from app.integrations.workforce_attendance import api as wa_api

        app.include_router(wa_api.router, prefix="/integrations/v1")
    return app


app = create_app()
