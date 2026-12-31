from typing import Literal

from pydantic import BaseModel, Field

ReleaseStatus = Literal["planned", "in_development", "released"]
DeployStatus = Literal["not_deployed", "deployed"]
ModuleScope = Literal["plant", "global"]


class ModuleCreate(BaseModel):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{1,31}$")
    scope: ModuleScope = "plant"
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
    scope: str
    name: str
    description: str | None
    entry_path: str | None
    release_status: str
    deploy_status: str


ReviewStatus = Literal["active", "in_development", "coming_soon"]


class ModuleReviewItem(BaseModel):

    key: str
    name: str
    description: str | None
    entry_path: str | None
    status: ReviewStatus = "active"
    scope: ModuleScope = "plant"


__all__ = ["ModuleCreate", "ModuleUpdate", "ModuleRead", "ModuleReviewItem"]
