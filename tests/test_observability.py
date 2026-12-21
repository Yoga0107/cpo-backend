import re

from app.core.events import Event, InProcessEventBus
from app.core.tracing import build_traceparent, parse_traceparent

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


def test_trace_id_propagates_or_is_generated(client):
    r = client.get("/api/v1/health", headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"})
    assert r.headers["X-Trace-ID"] == TRACE
    assert re.fullmatch(r"[0-9a-f]{32}", client.get("/api/v1/health").headers["X-Trace-ID"])


def test_traceparent_helpers():
    assert parse_traceparent(f"00-{TRACE}-00f067aa0ba902b7-01") == TRACE
    assert parse_traceparent("nonsense") is None
    assert parse_traceparent(f"00-{'0' * 32}-00f067aa0ba902b7-01") is None
    assert re.fullmatch(r"00-[0-9a-f]{32}-[0-9a-f]{16}-01", build_traceparent())


def test_metrics_use_route_templates(client):
    client.get("/api/v1/health")
    client.get("/api/v1/does-not-exist")
    text = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/api/v1/health",status="200"} 1' in text
    assert 'route="unmatched",status="404"' in text
    assert "does-not-exist" not in text
    client.patch("/api/v1/modules/some-key", json={})  # 401, but the route matched
    text = client.get("/metrics").text
    assert 'route="/api/v1/modules/{key}"' in text and "some-key" not in text
    assert 'http_request_duration_seconds_bucket{method="GET",route="/api/v1/health",le="+Inf"} 1' in text


def test_error_responses_keep_request_id(client, app):
    @app.get("/boom")
    def boom():
        raise RuntimeError("x")

    r = client.get("/boom", headers={"X-Request-ID": "rid-1"})
    assert r.status_code == 500 and r.json()["meta"]["request_id"] == "rid-1"


def test_event_bus_isolates_failing_subscribers():
    bus, got = InProcessEventBus(), []
    bus.subscribe("a.b", lambda e: (_ for _ in ()).throw(RuntimeError("bad")))
    bus.subscribe("a.b", lambda e: got.append(e.payload))
    bus.publish(Event("a.b", {"k": 1}))
    assert got == [{"k": 1}]
