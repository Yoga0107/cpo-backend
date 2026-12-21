import uuid

from tests.conftest import PASSWORD


def _admin_and_user(make_user, login):
    make_user("root", admin=True)
    uid = make_user("bob")
    return login("root"), login("bob"), uid


def test_enforcement_401_403_200(make_user, login, client):
    admin, bob, _ = _admin_and_user(make_user, login)
    assert client.get("/api/v1/rbac/roles").status_code == 401
    r = bob.get("/api/v1/rbac/roles")
    assert r.status_code == 403 and r.json()["error"]["code"] == "permission_denied"
    r = admin.get("/api/v1/rbac/roles")
    assert r.status_code == 200
    assert r.json()["data"][0]["name"] == "admin" and "rbac.manage" in r.json()["data"][0]["permissions"]


def test_role_permission_user_flow(make_user, login):
    admin, bob, bob_id = _admin_and_user(make_user, login)
    assert admin.post("/api/v1/rbac/permissions", json={"code": "oee.report.read"}).status_code == 201
    role = admin.post("/api/v1/rbac/roles", json={"name": "viewer"}).json()["data"]
    r = admin.put(f"/api/v1/rbac/roles/{role['id']}/permissions",
                  json={"permission_codes": ["oee.report.read", "oee.access"]})
    assert r.json()["data"]["permissions"] == ["oee.access", "oee.report.read"]
    admin.put(f"/api/v1/rbac/users/{bob_id}/roles", json={"role_ids": [role["id"]]})
    assert bob.get("/api/v1/rbac/me/permissions").json()["data"]["permissions"] == [
        "oee.access", "oee.report.read"]


def test_validation_and_references(make_user, login):
    admin, _, _ = _admin_and_user(make_user, login)
    assert admin.post("/api/v1/rbac/permissions", json={"code": "Bad Code"}).status_code == 422
    assert admin.post("/api/v1/rbac/permissions", json={"code": "oee.access"}).status_code == 409
    role = admin.post("/api/v1/rbac/roles", json={"name": "ops"}).json()["data"]
    r = admin.put(f"/api/v1/rbac/roles/{role['id']}/permissions", json={"permission_codes": ["nope.nope"]})
    assert r.status_code == 404 and r.json()["error"]["code"] == "permission_not_found"
    r = admin.put(f"/api/v1/rbac/users/{uuid.uuid4()}/roles", json={"role_ids": [role["id"]]})
    assert r.status_code == 404  # user validated through the Identity interface
    r = admin.put(f"/api/v1/rbac/roles/{uuid.uuid4()}/permissions", json={"permission_codes": []})
    assert r.status_code == 404


def test_rbac_changes_are_audited(make_user, login, db):
    from sqlalchemy import select

    from app.domains.audit.models import AuditLog

    admin, _, _ = _admin_and_user(make_user, login)
    admin.post("/api/v1/rbac/roles", json={"name": "ops"})
    actions = {a.action for a in db.scalars(select(AuditLog))}
    assert {"rbac.role_created", "rbac.bootstrap_admin", "auth.login"} <= actions
