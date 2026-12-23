from pydantic import BaseModel, Field

from app.domains.identity.interface import UserCreate, UserDTO


class PlantAccess(BaseModel):
    plant_id: str
    modules: list[str] = Field(default_factory=list)


class UserCreateRequest(UserCreate):
    password: str = Field(min_length=1, max_length=1024)
    plants: list[PlantAccess] = Field(default_factory=list)


class UserAccessUpdate(BaseModel):
    plants: list[PlantAccess]


class UserAccessRead(BaseModel):
    user: UserDTO
    plants: list[PlantAccess]


__all__ = ["PlantAccess", "UserCreateRequest", "UserAccessUpdate", "UserAccessRead"]
