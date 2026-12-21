from typing import Literal

from pydantic import BaseModel, Field

ReleaseStatus = Literal["planned", "in_development", "released"]
DeployStatus = Literal["not_deployed", "deployed"]


class ModuleCreate(BaseModel):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{1,31}$")
    name: str = Field(min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=512)
    entry_path: str | None = Field(default=None, max_length=255)


class ModuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=512)
    entry_path: str | None = Field(default=None, max_length=255)
    release_status: ReleaseStatus | None = None
    deploy_status: DeployStatus | None = None


class ModuleRead(BaseModel):
    key: str
    name: str
    description: str | None
    entry_path: str | None
    release_status: str
    deploy_status: str


class ModuleReviewItem(BaseModel):
    """What Module Review shows a user: no status internals, no permission rules."""

    key: str
    name: str
    description: str | None
    entry_path: str | None


__all__ = ["ModuleCreate", "ModuleUpdate", "ModuleRead", "ModuleReviewItem"]
