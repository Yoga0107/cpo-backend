from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.exceptions import UnauthorizedError
from app.domains.auth import transport
from app.domains.auth.schemas import Principal
from app.domains.auth.service import AuthService


def get_current_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    token = transport.get_token(request)
    if not token:
        raise UnauthorizedError("Not authenticated")
    principal = AuthService(db).validate(token)
    if principal is None:
        raise UnauthorizedError("Session invalid or expired", code="session_invalid")
    return principal
