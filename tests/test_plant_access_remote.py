import pytest

from app.core.exceptions import AppError
from app.domains.rbac.client import RemoteRbacClient


@pytest.fixture
def rbac_remote(client):
    return RemoteRbacClient("http://testserver", http=client)


def test_remote_plant_scoped_permissions_and_access(make_user, login, rbac_remote):
    make_user("root", admin=True)
    uid = make_user("bob")
    admin = login("root")
    pid = admin.post("/api/v1/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    assert rbac_remote.get_user_plants(uid) == []
    rbac_remote.set_user_plant_access(uid, {pid: ["oee", "oee", "ipmans"]}, actor_id=uid)
    assert rbac_remote.get_user_plants(uid) == [pid]
    assert rbac_remote.is_member(uid, pid)
    assert rbac_remote.get_permissions(uid) == set()
    assert rbac_remote.get_permissions(uid, pid) == {"oee.access", "ipmans.access"}
    assert rbac_remote.has_module_access(uid, "oee", pid) and not rbac_remote.has_module_access(uid, "oee")
    assert rbac_remote.filter_accessible_modules(uid, ["oee", "productivity"], pid) == {"oee"}
    assert rbac_remote.get_user_access([uid]) == {uid: {pid: ["ipmans", "oee"]}}


def test_non_member_gets_no_plant_grants(make_user, rbac_remote, db):
    from app.domains.rbac.service import RbacService

    uid = make_user("bob")
    RbacService(db).set_user_plant_access(uid, {"p1": ["oee"]})
    db.commit()
    assert rbac_remote.get_permissions(uid, "p2") == set()
    assert rbac_remote.get_permissions(uid, "p1") == {"oee.access"}


def test_internal_plant_endpoints_require_service_token(client):
    assert client.get("/internal/v1/rbac/users/x/plants").status_code == 401
    assert client.put("/internal/v1/rbac/users/x/plant-access", json={"assignments": {}}).status_code == 401
    assert client.post("/internal/v1/rbac/users/access", json={"user_ids": []}).status_code == 401


def test_wrong_secret_is_remote_error(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("CPO_SERVICE_SECRET", "bad")
    get_settings.cache_clear()
    with pytest.raises(AppError) as exc:
        RemoteRbacClient("http://testserver", http=client).get_user_plants("x")
    assert exc.value.status_code == 502


def test_remote_member_counts_plant_access_and_identity_batch(make_user, login, client, rbac_remote):
    from app.domains.identity.client import RemoteIdentityClient

    make_user("root", admin=True)
    uid = make_user("bob")
    admin = login("root")
    pid = admin.post("/api/v1/plants", json={"code": "plant-a", "name": "A"}).json()["data"]["id"]
    rbac_remote.set_user_plant_access(uid, {pid: ["oee"]})
    assert rbac_remote.count_plant_members([pid, "missing"]) == {pid: 1, "missing": 0}
    assert rbac_remote.count_plant_members([]) == {}
    assert rbac_remote.get_plant_access(pid) == {uid: ["oee"]}
    ident = RemoteIdentityClient("http://testserver", http=client)
    assert [u.username for u in ident.get_users([uid, "garbage"])] == ["bob"]
    assert ident.get_users([]) == []


def test_new_internal_endpoints_require_service_token(client):
    assert client.post("/internal/v1/rbac/plants/member-counts", json={"plant_ids": []}).status_code == 401
    assert client.get("/internal/v1/rbac/plants/x/access").status_code == 401
    assert client.post("/internal/v1/identity/users/batch", json={"user_ids": []}).status_code == 401
