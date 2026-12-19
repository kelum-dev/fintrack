from fastapi import APIRouter, FastAPI

from app.config import get_settings
from app.health.router import router as health_router

# Read the settings now, so a missing one stops the API here and not during a request.
get_settings()

app = FastAPI(
    title="FinTrack API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

# Every feature's router is included here, so every route starts with /api.
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)

app.include_router(api_router)
