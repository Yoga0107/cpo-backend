from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class UserCreate(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=320)
    username: str = Field(pattern=r"^[a-z0-9_.-]{3,64}$")
    full_name: str | None = Field(default=None, max_length=255)

    @field_validator("email", "username", mode="before")
    @classmethod
    def _normalize(cls, v):
        return v.strip().lower() if isinstance(v, str) else v


class UserDTO(BaseModel):
    id: str
    email: str
    username: str
    full_name: str | None
    is_active: bool
    updated_at: datetime


class UserBatchQuery(BaseModel):
    user_ids: list[str]


__all__ = ["UserCreate", "UserDTO", "UserBatchQuery"]
