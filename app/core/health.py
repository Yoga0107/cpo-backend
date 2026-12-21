from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.exceptions import ServiceUnavailableError
from app.core.response import ApiResponse, ok

router = APIRouter(tags=["health"])


@router.get("/health", response_model=ApiResponse[dict])
def liveness():
    return ok({"status": "alive"})


@router.get("/health/ready", response_model=ApiResponse[dict])
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        raise ServiceUnavailableError("Database not reachable") from exc
    return ok({"status": "ready"})
