def _setup(make_user, login):
    make_user("root", admin=True)
    uid = make_user("bob")
    return login("root"), login("bob"), uid


def test_plant_management_requires_permission(make_user, login, client):
    admin, bob, _ = _setup(make_user, login)
    body = {"code": "Plant-A", "name": "Plant A"}
    assert client.post("/api/v1/plants", json=body).status_code == 401
    assert bob.post("/api/v1/plants", json=body).status_code == 403
    r = admin.post("/api/v1/plants", json=body)
    assert r.status_code == 201 and r.json()["data"]["code"] == "plant-a" and r.json()["data"]["is_active"]
    assert admin.post("/api/v1/plants", json=body).status_code == 409
    assert admin.post("/api/v1/plants", json={"code": "!", "name": "x"}).status_code == 422
    assert [p["code"] for p in admin.get("/api/v1/plants").json()["data"]] == ["plant-a"]
    assert bob.get("/api/v1/plants").status_code == 403


def test_update_plant(make_user, login):
    admin, _, _ = _setup(make_user, login)
    pid = admin.post("/api/v1/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    r = admin.patch(f"/api/v1/plants/{pid}", json={"name": "Renamed", "is_active": False})
    assert r.json()["data"]["name"] == "Renamed" and r.json()["data"]["is_active"] is False
    assert admin.patch("/api/v1/plants/00000000-0000-0000-0000-000000000000", json={"name": "x"}).status_code == 404
    assert admin.patch("/api/v1/plants/garbage", json={"name": "x"}).status_code == 404


def test_my_plants_returns_only_assigned_active_plants(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    p1 = admin.post("/api/v1/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    p2 = admin.post("/api/v1/plants", json={"code": "plant-b", "name": "B"}).json()["data"]["id"]
    admin.post("/api/v1/plants", json={"code": "plant-c", "name": "C"})
    assert bob.get("/api/v1/plants/me").json()["data"] == []
    admin.put(f"/api/v1/user-management/users/{bob_id}/access",
              json={"plants": [{"plant_id": p1, "modules": []}, {"plant_id": p2, "modules": []}]})
    assert [p["code"] for p in bob.get("/api/v1/plants/me").json()["data"]] == ["plant-a", "plant-b"]
    admin.patch(f"/api/v1/plants/{p1}", json={"is_active": False})
    assert [p["code"] for p in bob.get("/api/v1/plants/me").json()["data"]] == ["plant-b"]


def _plant(admin, code, name=None):
    return admin.post("/api/v1/plants", json={"code": code, "name": name or code.title()}).json()["data"]


def _assign(admin, user_id, plants):
    r = admin.put(f"/api/v1/user-management/users/{user_id}/access", json={"plants": plants})
    assert r.status_code == 200, r.text


def test_list_filters_search_and_member_counts(make_user, login):
    admin, _, bob_id = _setup(make_user, login)
    a, b = _plant(admin, "plant-a", "Cikarang"), _plant(admin, "plant-b", "Karawang")
    _assign(admin, bob_id, [{"plant_id": a["id"], "modules": []}, {"plant_id": b["id"], "modules": []}])
    admin.patch(f"/api/v1/plants/{b['id']}", json={"is_active": False})
    rows = {p["code"]: p for p in admin.get("/api/v1/plants").json()["data"]}
    assert rows["plant-a"]["member_count"] == 1 and rows["plant-b"]["member_count"] == 1
    active = admin.get("/api/v1/plants", params={"status": "active"}).json()["data"]
    assert [p["code"] for p in active] == ["plant-a"]
    inactive = admin.get("/api/v1/plants", params={"status": "inactive"}).json()["data"]
    assert [p["code"] for p in inactive] == ["plant-b"]
    assert [p["code"] for p in admin.get("/api/v1/plants", params={"q": "KARAW"}).json()["data"]] == ["plant-b"]
    assert [p["code"] for p in admin.get("/api/v1/plants", params={"q": "plant-"}).json()["data"]] == ["plant-a", "plant-b"]
    assert admin.get("/api/v1/plants", params={"status": "bogus"}).status_code == 422


def test_create_and_update_return_member_count(make_user, login):
    admin, _, _ = _setup(make_user, login)
    created = admin.post("/api/v1/plants", json={"code": "plant-a", "name": "A"}).json()["data"]
    assert created["member_count"] == 0
    updated = admin.patch(f"/api/v1/plants/{created['id']}", json={"name": "Renamed"}).json()["data"]
    assert updated["name"] == "Renamed" and updated["member_count"] == 0


def test_get_plant_and_unknown(make_user, login):
    admin, bob, _ = _setup(make_user, login)
    p = _plant(admin, "plant-a")
    assert admin.get(f"/api/v1/plants/{p['id']}").json()["data"]["code"] == "plant-a"
    assert admin.get("/api/v1/plants/00000000-0000-0000-0000-000000000000").status_code == 404
    assert admin.get("/api/v1/plants/garbage").status_code == 404
    assert bob.get(f"/api/v1/plants/{p['id']}").status_code == 403


def test_members_list_users_with_modules(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    carol_id = make_user("carol")
    p = _plant(admin, "plant-a")
    other = _plant(admin, "plant-b")
    for key in ("oee", "ipmans"):
        admin.post("/api/v1/modules", json={"key": key, "name": key.upper()})
    _assign(admin, bob_id, [{"plant_id": p["id"], "modules": ["oee", "ipmans"]}])
    _assign(admin, carol_id, [{"plant_id": p["id"], "modules": []}, {"plant_id": other["id"], "modules": ["oee"]}])
    members = admin.get(f"/api/v1/plants/{p['id']}/members").json()["data"]
    assert [(m["user"]["username"], m["modules"]) for m in members] == [("bob", ["ipmans", "oee"]), ("carol", [])]
    assert set(members[0]["user"]) == {"id", "email", "username", "full_name", "is_active", "updated_at"}
    assert admin.get(f"/api/v1/plants/{other['id']}/members").json()["data"][0]["user"]["username"] == "carol"
    assert admin.get("/api/v1/plants/garbage/members").status_code == 404
    assert bob.get(f"/api/v1/plants/{p['id']}/members").status_code == 403
