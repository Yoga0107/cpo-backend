def _setup(make_user, login):
    make_user("root", admin=True)
    uid = make_user("bob")
    return login("root"), login("bob"), uid


def _plant(admin, code):
    return admin.post("/api/v1/plants", json={"code": code, "name": code.upper()}).json()["data"]["id"]


def _release(admin, *keys):
    for key in keys:
        admin.post("/api/v1/modules", json={"key": key, "name": key.upper(), "entry_path": f"/{key}"})
        admin.patch(f"/api/v1/modules/{key}", json={"release_status": "released", "deploy_status": "deployed"})


def _assign(admin, user_id, plants):
    r = admin.put(f"/api/v1/user-management/users/{user_id}/access", json={"plants": plants})
    assert r.status_code == 200, r.text


def test_manage_endpoints_need_permission(make_user, login, client):
    admin, bob, _ = _setup(make_user, login)
    assert client.get("/api/v1/modules").status_code == 401
    assert bob.post("/api/v1/modules", json={"key": "oee", "name": "OEE"}).status_code == 403
    r = admin.post("/api/v1/modules", json={"key": "oee", "name": "OEE", "entry_path": "/oee"})
    assert r.status_code == 201 and r.json()["data"]["release_status"] == "planned"
    assert admin.post("/api/v1/modules", json={"key": "oee", "name": "dup"}).status_code == 409


def test_deploy_requires_release(make_user, login):
    admin, _, _ = _setup(make_user, login)
    admin.post("/api/v1/modules", json={"key": "oee", "name": "OEE"})
    r = admin.patch("/api/v1/modules/oee", json={"deploy_status": "deployed"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_status"
    r = admin.patch("/api/v1/modules/oee", json={"release_status": "released", "deploy_status": "deployed"})
    assert r.status_code == 200
    assert admin.patch("/api/v1/modules/missing", json={"name": "x"}).status_code == 404


def test_review_is_scoped_to_plant_and_filtered_by_status_and_access(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _release(admin, "oee", "productivity")
    admin.post("/api/v1/modules", json={"key": "ipmans", "name": "IPMANS"})
    _assign(admin, bob_id, [
        {"plant_id": p1, "modules": ["oee", "ipmans"]},
        {"plant_id": p2, "modules": ["productivity"]},
    ])
    first = bob.get("/api/v1/modules/review", params={"plant_id": p1}).json()["data"]
    second = bob.get("/api/v1/modules/review", params={"plant_id": p2}).json()["data"]
    assert [m["key"] for m in first] == ["oee"]
    assert [m["key"] for m in second] == ["productivity"]
    assert set(first[0]) == {"key", "name", "description", "entry_path", "status", "scope"}
    assert first[0]["status"] == "active"


def test_review_rejects_non_member_unknown_and_inactive_plants(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _release(admin, "oee")
    _assign(admin, bob_id, [{"plant_id": p1, "modules": ["oee"]}])
    r = bob.get("/api/v1/modules/review", params={"plant_id": p2})
    assert r.status_code == 403 and r.json()["error"]["code"] == "plant_forbidden"
    assert bob.get("/api/v1/modules/review").json()["data"] == []
    assert bob.get("/api/v1/modules/review", params={"plant_id": "nope"}).status_code == 404
    admin.patch(f"/api/v1/plants/{p1}", json={"is_active": False})
    assert bob.get("/api/v1/modules/review", params={"plant_id": p1}).status_code == 404


def test_global_role_access_applies_only_inside_assigned_plants(make_user, login):
    admin, _, _ = _setup(make_user, login)
    root_id = admin.get("/api/v1/auth/me").json()["data"]["id"]
    p1, p2 = _plant(admin, "plant-a"), _plant(admin, "plant-b")
    _release(admin, "oee")
    assert admin.get("/api/v1/modules/review", params={"plant_id": p1}).status_code == 403
    _assign(admin, root_id, [{"plant_id": p1, "modules": []}])
    assert [m["key"] for m in admin.get("/api/v1/modules/review", params={"plant_id": p1}).json()["data"]] == ["oee"]
    assert admin.get("/api/v1/modules/review", params={"plant_id": p2}).status_code == 403


def test_review_requires_login(client):
    assert client.get("/api/v1/modules/review", params={"plant_id": "x"}).status_code == 401


def test_review_can_include_upcoming_modules_for_display_only(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    p1 = _plant(admin, "plant-a")
    _release(admin, "oee")
    admin.post("/api/v1/modules", json={"key": "qms", "name": "Quality", "entry_path": "/qms"})
    admin.post("/api/v1/modules", json={"key": "energy", "name": "Energy"})
    admin.patch("/api/v1/modules/qms", json={"release_status": "in_development"})
    _assign(admin, bob_id, [{"plant_id": p1, "modules": ["oee"]}])
    default = bob.get("/api/v1/modules/review", params={"plant_id": p1}).json()["data"]
    assert [m["key"] for m in default] == ["oee"]
    full = bob.get("/api/v1/modules/review", params={"plant_id": p1, "include_upcoming": True}).json()["data"]
    assert [(m["key"], m["status"], m["entry_path"]) for m in full] == [
        ("oee", "active", "/oee"), ("energy", "coming_soon", None), ("qms", "in_development", None)]
    assert bob.get("/api/v1/modules/review", params={"plant_id": "nope", "include_upcoming": True}).status_code == 404
