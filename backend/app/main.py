from fastapi import APIRouter, FastAPI

from app.health.router import router as health_router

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
