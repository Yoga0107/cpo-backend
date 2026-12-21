"""Session transport (cookie). Swap this module to change cookie vs token strategy."""
from fastapi import Request, Response

from app.core.config import get_settings


def get_token(request: Request) -> str | None:
    return request.cookies.get(get_settings().session_cookie_name)


def set_token(response: Response, token: str, max_age: int) -> None:
    s = get_settings()
    response.set_cookie(
        s.session_cookie_name,
        token,
        max_age=max_age,
        httponly=True,
        secure=s.session_cookie_secure,
        samesite=s.session_cookie_samesite,
        path="/",
    )


def clear_token(response: Response) -> None:
    response.delete_cookie(get_settings().session_cookie_name, path="/")
