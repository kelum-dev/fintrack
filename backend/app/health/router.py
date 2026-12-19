from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


@router.get("")
def check_health() -> Health:
    """Report that the API is running. Checks nothing else, so it works without a database."""
    return Health()
