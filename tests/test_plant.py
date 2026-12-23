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
