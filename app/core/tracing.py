"""Minimal W3C trace-context propagation (no tracing library; swap for OpenTelemetry later)."""
import secrets

from app.core.logging import trace_id_ctx


def new_trace_id() -> str:
    return secrets.token_hex(16)


def parse_traceparent(value: str) -> str | None:
    parts = value.strip().split("-")
    if len(parts) != 4 or len(parts[1]) != 32:
        return None
    try:
        int(parts[1], 16)
    except ValueError:
        return None
    return None if parts[1] == "0" * 32 else parts[1]


def build_traceparent() -> str:
    return f"00-{trace_id_ctx.get() or new_trace_id()}-{secrets.token_hex(8)}-01"
