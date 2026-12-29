from pydantic import BaseModel, Field

PERMISSION_CODE_PATTERN = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,2}$"


class PermissionCreate(BaseModel):
    code: str = Field(pattern=PERMISSION_CODE_PATTERN, max_length=128)
    description: str | None = Field(default=None, max_length=255)


class PermissionRead(BaseModel):
    id: str
    code: str
    description: str | None


class RoleCreate(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    description: str | None = Field(default=None, max_length=255)


class RoleRead(BaseModel):
    id: str
    name: str
    description: str | None
    is_system: bool
    permissions: list[str]


class RolePermissionsUpdate(BaseModel):
    permission_codes: list[str]


class UserRolesUpdate(BaseModel):
    role_ids: list[str]


class PlantAccessUpdate(BaseModel):
    assignments: dict[str, list[str]]
    actor_id: str | None = None


class PlantMemberCountQuery(BaseModel):
    plant_ids: list[str]


class UserAccessQuery(BaseModel):
    user_ids: list[str]


__all__ = [
    "PlantAccessUpdate", "PlantMemberCountQuery", "UserAccessQuery",
    "PermissionCreate", "PermissionRead", "RoleCreate", "RoleRead",
    "RolePermissionsUpdate", "UserRolesUpdate",
]
