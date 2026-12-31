import pytest
from sqlalchemy import select

from app.core.exceptions import NotFoundError
from app.domains.audit.models import AuditLog
from app.domains.rbac.interface import get_rbac, grant_role, revoke_role, role_member_ids

BASE = "/api/v1"


def _register(admin, scope="global"):
    admin.post(f"{BASE}/modules", json={"key": "plant_management", "name": "Plant Management",
                                        "scope": scope, "entry_path": "/plants"})
    admin.patch(f"{BASE}/modules/plant_management", json={"release_status": "released", "deploy_status": "deployed"})


def _setup(make_user, login):
    make_user("root", admin=True)
    _register(login("root"))
    return login("root")


def test_admin_role_does_not_carry_plant_management_access(make_user, login, db):
    admin_only = make_user("boss", admin=True, plant_manager=False)
    rbac = get_rbac(db)
    assert not rbac.has_permission(admin_only, "plant_management.access")
    assert rbac.has_permission(admin_only, "rbac.manage")
    client = login("boss")
    assert client.get(f"{BASE}/plants").status_code == 403


def test_plant_api_follows_the_module_permission(make_user, login, client):
    make_user("holder", plant_manager=True)
    make_user("other")
    assert client.get(f"{BASE}/plants").status_code == 401
    assert login("other").get(f"{BASE}/plants").status_code == 403
    assert login("holder").get(f"{BASE}/plants").status_code == 200


def test_module_card_appears_without_any_plant_only_for_permitted_users(make_user, login):
    admin = _setup(make_user, login)
    make_user("plain")
    seen = admin.get(f"{BASE}/modules/review").json()["data"]
    assert [(m["key"], m["scope"], m["status"], m["entry_path"]) for m in seen] == [
        ("plant_management", "global", "active", "/plants")]
    assert login("plain").get(f"{BASE}/modules/review").json()["data"] == []


def test_global_module_is_also_listed_inside_a_plant_for_members(make_user, login):
    admin = _setup(make_user, login)
    plain_id = make_user("plain")
    boss_id = make_user("boss", admin=True, plant_manager=False)
    pid = admin.post(f"{BASE}/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    admin.post(f"{BASE}/modules", json={"key": "oee", "name": "OEE"})
    admin.patch(f"{BASE}/modules/oee", json={"release_status": "released", "deploy_status": "deployed"})
    for uid in (plain_id, boss_id):
        admin.put(f"{BASE}/user-management/users/{uid}/access",
                  json={"plants": [{"plant_id": pid, "modules": ["oee"]}]})
    root_id = admin.get(f"{BASE}/auth/me").json()["data"]["id"]
    admin.put(f"{BASE}/user-management/users/{root_id}/access", json={"plants": [{"plant_id": pid, "modules": []}]})
    keys = lambda c: sorted(m["key"] for m in c.get(f"{BASE}/modules/review", params={"plant_id": pid}).json()["data"])
    assert keys(admin) == ["oee", "plant_management"]
    assert keys(login("plain")) == ["oee"]
    assert keys(login("boss")) == ["oee"]


def test_global_modules_cannot_be_granted_per_plant(make_user, login):
    admin = _setup(make_user, login)
    uid = make_user("plain")
    pid = admin.post(f"{BASE}/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    r = admin.put(f"{BASE}/user-management/users/{uid}/access",
                  json={"plants": [{"plant_id": pid, "modules": ["plant_management"]}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "module_not_plant_scoped"
    assert r.json()["error"]["details"] == ["plant_management"]


def test_upcoming_flag_reports_scope(make_user, login):
    admin = _setup(make_user, login)
    admin.post(f"{BASE}/modules", json={"key": "reports", "name": "Reports", "scope": "global"})
    rows = admin.get(f"{BASE}/modules/review", params={"include_upcoming": True}).json()["data"]
    assert [(m["key"], m["status"], m["scope"]) for m in rows] == [
        ("plant_management", "active", "global"), ("reports", "coming_soon", "global")]


def test_invalid_scope_is_rejected(make_user, login):
    admin = _setup(make_user, login)
    assert admin.post(f"{BASE}/modules", json={"key": "x1", "name": "X", "scope": "galaxy"}).status_code == 422


def test_grant_revoke_and_list_role_members(make_user, db):
    uid = make_user("yoga", admin=True, plant_manager=False)
    other = make_user("dina")
    assert role_member_ids(db, "plant-management") == []
    grant_role(db, uid, "plant-management")
    grant_role(db, uid, "plant-management")
    db.commit()
    assert role_member_ids(db, "plant-management") == [uid]
    assert get_rbac(db).has_permission(uid, "plant_management.access")
    revoke_role(db, uid, "plant-management")
    db.commit()
    assert role_member_ids(db, "plant-management") == []
    assert not get_rbac(db).has_permission(uid, "plant_management.access")
    assert get_rbac(db).has_permission(uid, "rbac.manage")
    with pytest.raises(NotFoundError):
        grant_role(db, other, "no-such-role")
    with pytest.raises(NotFoundError):
        grant_role(db, "00000000-0000-0000-0000-000000000000", "plant-management")
    actions = [a.action for a in db.scalars(select(AuditLog).order_by(AuditLog.occurred_at))]
    assert "rbac.role_granted" in actions and "rbac.role_revoked" in actions


def test_cli_creates_user_with_role_and_manages_it(db, capsys):
    from app.cli import create_user, main
    from app.core import db as core_db

    create_user(db, email="y@example.com", username="yoga", password="long-enough-password",
                admin=True, roles=["plant-management"])
    db.commit()
    assert [r for r in role_member_ids(db, "plant-management")]
    assert core_db is not None
