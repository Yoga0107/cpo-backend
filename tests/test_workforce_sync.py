from datetime import timedelta

from sqlalchemy import select

from app.core.time import utcnow
from app.domains.identity.models import User

URL = "/integrations/v1/workforce-attendance/sync/users"


def test_sync_requires_the_attendance_service(client, make_user, service_headers):
    make_user("alice")
    assert client.get(URL).status_code == 401
    r = client.get(URL, headers=service_headers("cpo-test", "s3cret"))  # valid service, wrong one
    assert r.status_code == 403
    assert client.get(URL, headers=service_headers("workforce_attendance", "wa-secret")).status_code == 200


def test_full_incremental_and_paging_without_secrets(client, make_user, db, service_headers):
    for n in ("user1", "user2", "user3"):
        make_user(n)
    h = service_headers("workforce_attendance", "wa-secret")
    seen, after = [], None
    while True:
        params = {"limit": 2, **({"after_id": after} if after else {})}
        page = client.get(URL, params=params, headers=h).json()["data"]
        seen += [u["username"] for u in page["items"]]
        if not page["has_more"]:
            break
        after = page["next_after_id"]
    assert sorted(seen) == ["user1", "user2", "user3"] and len(seen) == 3
    assert "password" not in str(page).lower()

    old = utcnow() - timedelta(days=2)
    for u in db.scalars(select(User)):
        u.updated_at = old
    db.scalars(select(User).where(User.username == "user2")).one().updated_at = utcnow()
    db.commit()
    since = (utcnow() - timedelta(hours=1)).isoformat()
    inc = client.get(URL, params={"updated_since": since}, headers=h).json()["data"]
    assert [u["username"] for u in inc["items"]] == ["user2"]
    assert client.get(URL, params={"after_id": "zzz"}, headers=h).status_code == 422
