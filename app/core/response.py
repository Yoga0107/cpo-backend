"""Standard response envelope used by every endpoint."""
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from app.core.logging import request_id_ctx

T = TypeVar("T")


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any | None = None


class Meta(BaseModel):
    request_id: str | None = None


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    data: T | None = None
    error: ErrorBody | None = None
    meta: Meta = Meta()


def ok(data: T | None = None) -> ApiResponse[T]:
    return ApiResponse[T](success=True, data=data, meta=Meta(request_id=request_id_ctx.get()))


def fail(code: str, message: str, details: Any | None = None) -> ApiResponse[None]:
    return ApiResponse[None](
        success=False,
        error=ErrorBody(code=code, message=message, details=details),
        meta=Meta(request_id=request_id_ctx.get()),
    )
