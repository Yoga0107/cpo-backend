from datetime import timedelta

from sqlalchemy import select

from app.core.time import as_utc, utcnow
from app.domains.audit.models import AuditLog
from app.domains.auth import notifier
from app.domains.auth.models import PasswordResetRequest, UserSession
from tests.conftest import PASSWORD


def test_login_by_username_and_email_sets_httponly_cookie(client, make_user):
    make_user("alice")
    for ident in ("alice", "ALICE@example.com"):
        r = client.post("/api/v1/auth/login", json={"identifier": ident, "password": PASSWORD})
        assert r.status_code == 200
        assert r.json()["data"]["username"] == "alice"
        cookie = r.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=lax" in cookie


def test_me_requires_session_and_returns_user(client, make_user):
    make_user("alice")
    assert client.get("/api/v1/auth/me").status_code == 401
    client.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    assert client.get("/api/v1/auth/me").json()["data"]["email"] == "alice@example.com"


def test_bad_password_and_unknown_user_look_identical_and_are_audited(client, make_user, db):
    make_user("alice")
    a = client.post("/api/v1/auth/login", json={"identifier": "alice", "password": "wrong-password-1"})
    b = client.post("/api/v1/auth/login", json={"identifier": "nobody", "password": "wrong-password-1"})
    assert a.status_code == b.status_code == 401
    assert a.json()["error"] == b.json()["error"]
    assert "set-cookie" not in a.headers
    rows = db.scalars(select(AuditLog).where(AuditLog.action == "auth.login", AuditLog.outcome == "failure")).all()
    assert len(rows) == 2
    assert all("wrong-password" not in str(r.details) for r in rows)


def test_logout_revokes_session(client, make_user):
    make_user("alice")
    client.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    assert client.post("/api/v1/auth/logout").json()["data"] == {"logged_out": True}
    assert client.get("/api/v1/auth/me").status_code == 401


def test_expired_session_is_rejected(client, make_user, db):
    make_user("alice")
    client.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    row = db.scalars(select(UserSession)).one()
    row.expires_at = utcnow() - timedelta(seconds=1)
    db.commit()
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_invalid"


def test_remember_me_extends_session_ttl(client_factory, make_user, db):
    make_user("alice")
    c1, c2 = client_factory(), client_factory()
    c1.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    c2.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD, "remember_me": True})
    short, long_ = sorted(db.scalars(select(UserSession)).all(), key=lambda s: s.remember_me)
    assert as_utc(long_.expires_at) - as_utc(short.expires_at) > timedelta(days=20)


def test_session_token_is_stored_hashed(client, make_user, db):
    make_user("alice")
    r = client.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    raw = client.cookies.get("cpo_session")
    assert raw and db.scalars(select(UserSession)).one().token_hash != raw


def test_forgot_password_is_uniform_and_notifies_without_logging_token(client, make_user, db):
    make_user("alice")
    sent = []

    class Spy:
        def send(self, *, email, token):
            sent.append((email, token))

    notifier.set_notifier(Spy())
    try:
        known = client.post("/api/v1/auth/password/forgot", json={"identifier": "alice"})
        unknown = client.post("/api/v1/auth/password/forgot", json={"identifier": "ghost"})
    finally:
        notifier.set_notifier(notifier.NullNotifier())
    assert known.status_code == unknown.status_code == 202
    assert known.json()["data"] == unknown.json()["data"] == {"accepted": True}
    assert len(sent) == 1 and sent[0][0] == "alice@example.com"
    row = db.scalars(select(PasswordResetRequest)).one()
    assert row.token_hash != sent[0][1]


def test_inactive_user_cannot_login(client, make_user, db):
    from app.domains.identity.models import User

    make_user("alice")
    db.scalars(select(User)).one().is_active = False
    db.commit()
    r = client.post("/api/v1/auth/login", json={"identifier": "alice", "password": PASSWORD})
    assert r.status_code == 401


def test_weak_password_rejected(db):
    import pytest

    from app.cli import create_user
    from app.core.exceptions import UnprocessableError

    with pytest.raises(UnprocessableError):
        create_user(db, email="w@example.com", username="weak", password="short")
