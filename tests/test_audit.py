from sqlalchemy import select

from app.core.logging import redact
from app.domains.audit.interface import AuditEvent, get_audit
from app.domains.audit.models import AuditLog


def test_record_persists_event(db):
    get_audit(db).record(
        AuditEvent(action="auth.login", actor_id="u1", resource_type="user", resource_id="u1")
    )
    db.commit()
    row = db.scalars(select(AuditLog)).one()
    assert row.action == "auth.login" and row.actor_id == "u1" and row.outcome == "success"


def test_record_redacts_secrets_in_details(db):
    get_audit(db).record(
        AuditEvent(
            action="auth.login",
            outcome="failure",
            details={"username": "a", "password": "hunter2", "nested": {"api_token": "x"}},
        )
    )
    db.commit()
    row = db.scalars(select(AuditLog)).one()
    assert row.details == {"username": "a", "password": "***", "nested": {"api_token": "***"}}


def test_redact_handles_lists():
    assert redact([{"secret": "s", "ok": 1}]) == [{"secret": "***", "ok": 1}]
