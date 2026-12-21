from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=320, description="email or username")
    password: str = Field(min_length=1, max_length=1024)
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=320)


class Principal(BaseModel):
    """The authenticated caller, as other domains see it."""

    user_id: str
    session_id: str


__all__ = ["LoginRequest", "ForgotPasswordRequest", "Principal"]
