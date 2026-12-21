def _setup(make_user, login):
    make_user("root", admin=True)
    uid = make_user("bob")
    return login("root"), login("bob"), uid


def _grant(admin, user_id, codes, role_name):
    role = admin.post("/api/v1/rbac/roles", json={"name": role_name}).json()["data"]
    admin.put(f"/api/v1/rbac/roles/{role['id']}/permissions", json={"permission_codes": codes})
    admin.put(f"/api/v1/rbac/users/{user_id}/roles", json={"role_ids": [role["id"]]})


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


def test_review_shows_only_released_deployed_and_permitted(make_user, login):
    admin, bob, bob_id = _setup(make_user, login)
    for key in ("oee", "productivity", "ipmans"):
        admin.post("/api/v1/modules", json={"key": key, "name": key.upper(), "entry_path": f"/{key}"})
    admin.patch("/api/v1/modules/oee", json={"release_status": "released", "deploy_status": "deployed"})
    admin.patch("/api/v1/modules/productivity", json={"release_status": "released", "deploy_status": "deployed"})
    # bob may access oee and ipmans; ipmans is not released, productivity is not permitted
    _grant(admin, bob_id, ["oee.access", "ipmans.access"], "limited")
    keys = [m["key"] for m in bob.get("/api/v1/modules/review").json()["data"]]
    assert keys == ["oee"]
    assert set(bob.get("/api/v1/modules/review").json()["data"][0]) == {"key", "name", "description", "entry_path"}
    assert sorted(m["key"] for m in admin.get("/api/v1/modules/review").json()["data"]) == ["oee", "productivity"]


def test_review_requires_login(client):
    assert client.get("/api/v1/modules/review").status_code == 401
