import pytest

from app.cli import create_user
from app.core.exceptions import ConflictError
from app.domains.rbac.interface import get_rbac


def test_create_admin_user_gets_admin_permissions(db):
    uid = create_user(db, email="a@example.com", username="adm", password="long-enough-password", admin=True)
    assert get_rbac(db).has_permission(uid, "rbac.manage")


def test_plain_user_has_no_permissions_and_duplicates_conflict(db):
    uid = create_user(db, email="p@example.com", username="plain", password="long-enough-password")
    assert get_rbac(db).get_permissions(uid) == set()
    with pytest.raises(ConflictError):
        create_user(db, email="p@example.com", username="plain2", password="long-enough-password")
