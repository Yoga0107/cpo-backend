from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.exceptions import UnauthorizedError
from app.core.response import ApiResponse, ok
from app.core.time import utcnow
from app.domains.auth import transport
from app.domains.auth.dependencies import get_current_principal
from app.domains.auth.schemas import ForgotPasswordRequest, LoginRequest, Principal
from app.domains.auth.service import AuthService
from app.domains.identity.interface import UserDTO

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=ApiResponse[UserDTO])
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    result = AuthService(db).login(
        body.identifier,
        body.password,
        remember_me=body.remember_me,
        user_agent=request.headers.get("user-agent"),
        ip=request.client.host if request.client else None,
    )
    if result is None:
        db.commit()  # persist the failure audit row before returning 401
        raise UnauthorizedError("Invalid credentials", code="invalid_credentials")
    db.commit()
    transport.set_token(response, result.token, int((result.expires_at - utcnow()).total_seconds()))
    return ok(result.user)


@router.post("/logout", response_model=ApiResponse[dict])
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = transport.get_token(request)
    if token:
        AuthService(db).logout(token)
        db.commit()
    transport.clear_token(response)
    return ok({"logged_out": True})


@router.get("/me", response_model=ApiResponse[UserDTO])
def me(principal: Principal = Depends(get_current_principal), db: Session = Depends(get_db)):
    return ok(AuthService(db).me(principal.user_id))


@router.post("/password/forgot", status_code=202, response_model=ApiResponse[dict])
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    AuthService(db).forgot_password(body.identifier)
    db.commit()
    return ok({"accepted": True})
