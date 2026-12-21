from app.core.exceptions import AppError, NotFoundError


def test_liveness_uses_standard_envelope(client):
    r = client.get("/api/v1/health")
    body = r.json()
    assert r.status_code == 200
    assert body["success"] is True and body["data"] == {"status": "alive"}
    assert body["error"] is None
    assert body["meta"]["request_id"] == r.headers["X-Request-ID"]


def test_readiness_checks_db(client):
    assert client.get("/api/v1/health/ready").json()["data"] == {"status": "ready"}


def test_request_id_is_propagated(client):
    r = client.get("/api/v1/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"
    assert r.json()["meta"]["request_id"] == "abc123"


def test_unknown_route_uses_error_shape(client):
    r = client.get("/api/v1/nope")
    body = r.json()
    assert r.status_code == 404
    assert body["success"] is False and body["error"]["code"] == "not_found"


def test_app_error_and_unhandled_error_shapes(client):
    app = client.app

    @app.get("/boom-app")
    def boom_app():
        raise NotFoundError("thing missing", details={"id": 1})

    @app.get("/boom-raw")
    def boom_raw():
        raise RuntimeError("secret internals")

    r = client.get("/boom-app")
    assert r.status_code == 404
    assert r.json()["error"] == {"code": "not_found", "message": "thing missing", "details": {"id": 1}}

    r = client.get("/boom-raw")
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert "secret internals" not in r.text


def test_validation_error_shape(client):
    app = client.app

    @app.get("/needs-int")
    def needs_int(n: int):
        return {"n": n}

    r = client.get("/needs-int?n=abc")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"
