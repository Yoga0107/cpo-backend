import argparse
import getpass
import os
import sys

from sqlalchemy.orm import Session

from app.core.db import get_session_factory
from app.domains.auth.interface import set_password
from app.domains.identity.interface import UserCreate, get_identity
from app.domains.rbac.interface import bootstrap_admin, grant_role, revoke_role, role_member_ids


def create_user(
    session: Session, *, email: str, username: str, password: str,
    full_name: str | None = None, admin: bool = False, roles: list[str] | None = None,
) -> str:
    user = get_identity(session).create_user(UserCreate(email=email, username=username, full_name=full_name))
    set_password(session, user.id, password)
    if admin:
        bootstrap_admin(session, user.id)
    for role in roles or []:
        grant_role(session, user.id, role)
    return user.id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cpo")
    sub = parser.add_subparsers(dest="command", required=True)
    cu = sub.add_parser("create-user", help="create a user with a local password")
    cu.add_argument("--email", required=True)
    cu.add_argument("--username", required=True)
    cu.add_argument("--full-name")
    cu.add_argument("--admin", action="store_true", help="grant the system admin role")
    cu.add_argument("--role", action="append", default=[], help="also grant this role (repeatable)")
    for name in ("grant-role", "revoke-role"):
        sp = sub.add_parser(name)
        sp.add_argument("--username", required=True)
        sp.add_argument("--role", required=True)
    rm = sub.add_parser("role-members", help="list usernames holding a role")
    rm.add_argument("--role", required=True)
    args = parser.parse_args(argv)

    with get_session_factory()() as session:
        if args.command == "create-user":
            password = os.environ.get("CPO_NEW_USER_PASSWORD") or getpass.getpass("Password: ")
            user_id = create_user(session, email=args.email, username=args.username, password=password,
                                  full_name=args.full_name, admin=args.admin, roles=args.role)
            session.commit()
            print(f"created user {user_id}")
        elif args.command in ("grant-role", "revoke-role"):
            user = get_identity(session).find_by_login(args.username)
            if not user:
                print(f"user not found: {args.username}", file=sys.stderr)
                return 1
            (grant_role if args.command == "grant-role" else revoke_role)(session, user.id, args.role)
            session.commit()
            print(f"{args.command} {args.role}: {user.username}")
        else:
            ids = role_member_ids(session, args.role)
            for user in get_identity(session).get_users(ids):
                print(f"{user.username}\t{user.email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
