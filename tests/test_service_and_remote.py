import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.exceptions import AppError, UnauthorizedError
from app.core.service_auth import SERVICE_HEADER, sign_service_token, verify_service_token
from app.domains.audit.client import RemoteAuditClient
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.audit.models import AuditLog
from app.domains.identity.client import RemoteIdentityClient
from app.domains.identity.interface import UserCreate
from app.domains.rbac.client import RemoteRbacClient

SECRETS = {"svc": "k"}


def test_token_roundtrip_and_failures():
    t = sign_service_token("svc", "k", now=1000)
    assert verify_service_token(t, SECRETS, 60, now=1010) == "svc"
    for bad, now in [(t, 2000), (sign_service_token("svc", "wrong", now=1000), 1000),
                     (sign_service_token("other", "k", now=1000), 1000), ("garbage", 1000), ("a:b:c", 1000)]:
        with pytest.raises(UnauthorizedError):
            verify_service_token(bad, SECRETS, 60, now=now)


def test_internal_endpoint_auth(client, service_headers):
    body = {"action": "x.y"}
    assert client.post("/internal/v1/audit/events", json=body).status_code == 401
    assert client.post("/internal/v1/audit/events", json=body,
                       headers={SERVICE_HEADER: "svc:1:deadbeef"}).status_code == 401
    old = {SERVICE_HEADER: sign_service_token("cpo-test", "s3cret", now=time.time() - 3600)}
    assert client.post("/internal/v1/audit/events", json=body, headers=old).status_code == 401
    assert client.post("/internal/v1/audit/events", json=body, headers=service_headers()).status_code == 201


def test_remote_audit_client_persists_via_internal_api(client, db):
    RemoteAuditClient("http://testserver", http=client).record(
        AuditEvent(action="remote.test", actor_id="u1", details={"password": "p"}))
    row = db.scalars(select(AuditLog).where(AuditLog.action == "remote.test")).one()
    assert row.actor_id == "u1" and row.details == {"password": "***"}


def test_remote_identity_client(client):
    ident = RemoteIdentityClient("http://testserver", http=client)
    u = ident.create_user(UserCreate(email="r@example.com", username="remote", full_name="R"))
    assert ident.get_user(u.id).username == "remote"
    assert ident.find_by_login("R@example.com").id == u.id
    assert ident.get_user("00000000-0000-0000-0000-000000000000") is None
    assert ident.find_by_login("nobody") is None
    assert [x.id for x in ident.list_users()] == [u.id]
    with pytest.raises(AppError) as exc:
        ident.create_user(UserCreate(email="r@example.com", username="other"))
    assert exc.value.code == "user_exists" and exc.value.status_code == 409


def test_remote_rbac_client(client, make_user):
    uid = make_user("root", admin=True)
    rbac = RemoteRbacClient("http://testserver", http=client)
    assert "rbac.manage" in rbac.get_permissions(uid)
    assert rbac.has_module_access(uid, "oee")
    assert rbac.filter_accessible_modules(uid, ["oee", "nope"]) == {"oee"}


def test_wrong_secret_surfaces_as_remote_error(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("CPO_SERVICE_SECRET", "not-the-secret")
    get_settings.cache_clear()
    with pytest.raises(AppError) as exc:
        RemoteAuditClient("http://testserver", http=client).record(AuditEvent(action="a.b"))
    assert exc.value.status_code == 502


def test_factories_switch_to_remote_by_config(db, monkeypatch):
    from app.core.config import get_settings
    from app.domains.identity.interface import get_identity
    from app.domains.rbac.interface import get_rbac

    monkeypatch.setenv("CPO_REMOTE_AUDIT_URL", "http://audit")
    monkeypatch.setenv("CPO_REMOTE_IDENTITY_URL", "http://identity")
    monkeypatch.setenv("CPO_REMOTE_RBAC_URL", "http://rbac")
    get_settings.cache_clear()
    assert isinstance(get_audit(db), RemoteAuditClient)
    assert isinstance(get_identity(db), RemoteIdentityClient)
    assert isinstance(get_rbac(db), RemoteRbacClient)


def test_enabled_domains_limit_mounted_routes(engine, monkeypatch):
    from app.core.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("CPO_ENABLED_DOMAINS", "identity,audit")
    get_settings.cache_clear()
    c = TestClient(create_app(), raise_server_exceptions=False)
    assert c.post("/api/v1/auth/login", json={"identifier": "a", "password": "b"}).status_code == 404
    paths = set(c.get("/openapi.json").json()["paths"])
    assert "/internal/v1/identity/users" in paths and "/api/v1/modules" not in paths


def test_unknown_domain_is_rejected(monkeypatch):
    from app.core.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("CPO_ENABLED_DOMAINS", "bogus")
    get_settings.cache_clear()
    with pytest.raises(ValueError):
        create_app()
