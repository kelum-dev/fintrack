from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.config import SettingsDep
from app.database import can_connect

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ready", "unavailable"]


@router.get("")
def check_health() -> Health:
    """Report that the API is running. Checks nothing else, so it works without a database."""
    return Health()


@router.get("/ready", responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Readiness}})
def check_readiness(settings: SettingsDep, response: Response) -> Readiness:
    """Report whether the API can do useful work, which needs the database."""
    if can_connect(settings):
        return Readiness(status="ready")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Readiness(status="unavailable")
