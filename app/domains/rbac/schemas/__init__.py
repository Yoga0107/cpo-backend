from pydantic import BaseModel, Field

# ASSUMPTION: permission code = "<module>.<resource>.<action>" (e.g. oee.report.read) or the
# module-level "<module>.access". Replaceable: only this pattern encodes the convention.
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


__all__ = [
    "PermissionCreate", "PermissionRead", "RoleCreate", "RoleRead",
    "RolePermissionsUpdate", "UserRolesUpdate",
]
