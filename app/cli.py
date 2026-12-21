"""Operational CLI. Orchestrates domains only through their interfaces.

  CPO_NEW_USER_PASSWORD=... python -m app.cli create-user --email a@b.co --username admin --admin
"""
import argparse
import getpass
import os
import sys

from sqlalchemy.orm import Session

from app.core.db import get_session_factory
from app.domains.auth.interface import set_password
from app.domains.identity.interface import UserCreate, get_identity
from app.domains.rbac.interface import bootstrap_admin


def create_user(
    session: Session, *, email: str, username: str, password: str,
    full_name: str | None = None, admin: bool = False,
) -> str:
    user = get_identity(session).create_user(UserCreate(email=email, username=username, full_name=full_name))
    set_password(session, user.id, password)
    if admin:
        bootstrap_admin(session, user.id)
    return user.id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cpo")
    sub = parser.add_subparsers(dest="command", required=True)
    cu = sub.add_parser("create-user", help="create a user with a local password")
    cu.add_argument("--email", required=True)
    cu.add_argument("--username", required=True)
    cu.add_argument("--full-name")
    cu.add_argument("--admin", action="store_true", help="grant the system admin role")
    args = parser.parse_args(argv)

    # Password comes from env or a prompt, never from argv (would leak via process list/history).
    password = os.environ.get("CPO_NEW_USER_PASSWORD") or getpass.getpass("Password: ")
    with get_session_factory()() as session:
        user_id = create_user(session, email=args.email, username=args.username, password=password,
                              full_name=args.full_name, admin=args.admin)
        session.commit()
    print(f"created user {user_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
