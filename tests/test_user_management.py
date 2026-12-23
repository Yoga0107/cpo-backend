from sqlalchemy import select

from app.domains.audit.models import AuditLog
from tests.conftest import PASSWORD

BASE = "/api/v1/user-management"


def _setup(make_user, login):
    make_user("root", admin=True)
    make_user("bob")
    return login("root"), login("bob")


def _plant(admin, code):
    return admin.post("/api/v1/plants", json={"code": code, "name": code.upper()}).json()["data"]["id"]


def _modules(admin, *keys):
    for key in keys:
        admin.post("/api/v1/modules", json={"key": key, "name": key.upper()})
        admin.patch(f"/api/v1/modules/{key}", json={"release_status": "released", "deploy_status": "deployed"})


def _new_user(username="carol", plants=None, password=PASSWORD):
    return {"email": f"{username}@example.com", "username": username, "full_name": "C",
            "password": password, "plants": plants or []}


def test_requires_permission(make_user, login, client):
    admin, bob = _setup(make_user, login)
    assert client.get(f"{BASE}/users").status_code == 401
    assert bob.get(f"{BASE}/users").status_code == 403
    assert bob.post(f"{BASE}/users", json=_new_user()).status_code == 403
    assert admin.get(f"{BASE}/users").status_code == 200


def test_create_user_with_plants_and_modules_then_login_and_review(make_user, login, client_factory):
    admin, _ = _setup(make_user, login)
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _modules(admin, "oee", "productivity")
    r = admin.post(f"{BASE}/users", json=_new_user(plants=[
        {"plant_id": p1, "modules": ["oee", "productivity"]},
        {"plant_id": p2, "modules": ["productivity"]},
    ]))
    assert r.status_code == 201, r.text
    assert {p["plant_id"]: p["modules"] for p in r.json()["data"]["plants"]} == {
        p1: ["oee", "productivity"], p2: ["productivity"]}
    carol = login("carol")
    assert [p["code"] for p in carol.get("/api/v1/plants/me").json()["data"]] == ["plant-a", "plant-b"]
    keys = lambda pid: [m["key"] for m in carol.get("/api/v1/modules/review", params={"plant_id": pid}).json()["data"]]
    assert keys(p1) == ["oee", "productivity"] and keys(p2) == ["productivity"]
    assert carol.get(f"{BASE}/users").status_code == 403


def test_replace_access_removes_old_plants_and_modules(make_user, login):
    admin, bob = _setup(make_user, login)
    bob_id = bob.get("/api/v1/auth/me").json()["data"]["id"]
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _modules(admin, "oee", "productivity")
    admin.put(f"{BASE}/users/{bob_id}/access", json={"plants": [
        {"plant_id": p1, "modules": ["oee"]}, {"plant_id": p2, "modules": ["productivity"]}]})
    r = admin.put(f"{BASE}/users/{bob_id}/access", json={"plants": [{"plant_id": p2, "modules": ["oee"]}]})
    assert [(p["plant_id"], p["modules"]) for p in r.json()["data"]["plants"]] == [(p2, ["oee"])]
    assert bob.get("/api/v1/modules/review", params={"plant_id": p1}).status_code == 403
    assert [m["key"] for m in bob.get("/api/v1/modules/review", params={"plant_id": p2}).json()["data"]] == ["oee"]
    admin.put(f"{BASE}/users/{bob_id}/access", json={"plants": []})
    assert bob.get("/api/v1/plants/me").json()["data"] == []


def test_validation(make_user, login):
    admin, bob = _setup(make_user, login)
    bob_id = bob.get("/api/v1/auth/me").json()["data"]["id"]
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _modules(admin, "oee")
    admin.patch(f"/api/v1/plants/{p2}", json={"is_active": False})
    put = lambda plants: admin.put(f"{BASE}/users/{bob_id}/access", json={"plants": plants})
    r = put([{"plant_id": "00000000-0000-0000-0000-000000000000", "modules": []}])
    assert r.status_code == 404 and r.json()["error"]["code"] == "plant_not_found"
    assert put([{"plant_id": p2, "modules": []}]).json()["error"]["code"] == "plant_not_found"
    r = put([{"plant_id": p1, "modules": ["ghost"]}])
    assert r.status_code == 404 and r.json()["error"]["code"] == "module_not_found"
    r = put([{"plant_id": p1, "modules": []}, {"plant_id": p1, "modules": []}])
    assert r.status_code == 422 and r.json()["error"]["code"] == "duplicate_plant"
    assert admin.put(f"{BASE}/users/00000000-0000-0000-0000-000000000000/access", json={"plants": []}).status_code == 404
    assert admin.get(f"{BASE}/users/00000000-0000-0000-0000-000000000000").status_code == 404


def test_create_user_failures_leave_no_user(make_user, login):
    admin, _ = _setup(make_user, login)
    assert admin.post(f"{BASE}/users", json=_new_user(password="short")).status_code == 422
    assert admin.post(f"{BASE}/users", json=_new_user("bob")).status_code == 409
    r = admin.post(f"{BASE}/users", json=_new_user("dave", plants=[{"plant_id": "x", "modules": []}]))
    assert r.status_code == 404
    usernames = [u["user"]["username"] for u in admin.get(f"{BASE}/users").json()["data"]]
    assert "carol" not in usernames and "dave" not in usernames and "bob" in usernames


def test_list_and_get_include_access_and_audit_is_recorded(make_user, login, db):
    admin, bob = _setup(make_user, login)
    p1 = _plant(admin, "plant-a")
    _modules(admin, "oee")
    created = admin.post(f"{BASE}/users", json=_new_user(plants=[{"plant_id": p1, "modules": ["oee"]}])).json()["data"]
    listing = {u["user"]["username"]: u["plants"] for u in admin.get(f"{BASE}/users").json()["data"]}
    assert listing["carol"] == [{"plant_id": p1, "modules": ["oee"]}] and listing["bob"] == []
    assert admin.get(f"{BASE}/users/{created['user']['id']}").json()["data"]["plants"] == listing["carol"]
    page = admin.get(f"{BASE}/users", params={"limit": 1}).json()["data"]
    assert len(page) == 1
    actions = {a.action for a in db.scalars(select(AuditLog))}
    assert {"user_management.user_created", "rbac.user_plant_access_set"} <= actions
    assert "password" not in str(db.scalars(select(AuditLog.details)).all()).lower().replace("***", "")
