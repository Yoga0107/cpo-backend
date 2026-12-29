from pydantic import BaseModel, Field, field_validator

from app.domains.identity.interface import UserDTO


class PlantCreate(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,31}$")
    name: str = Field(min_length=1, max_length=128)

    @field_validator("code", mode="before")
    @classmethod
    def _lower(cls, v):
        return v.strip().lower() if isinstance(v, str) else v


class PlantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    is_active: bool | None = None


class PlantDTO(BaseModel):
    id: str
    code: str
    name: str
    is_active: bool


class PlantAdminRead(PlantDTO):
    member_count: int = 0


class PlantMemberRead(BaseModel):
    user: UserDTO
    modules: list[str]


__all__ = ["PlantCreate", "PlantUpdate", "PlantDTO", "PlantAdminRead", "PlantMemberRead"]
