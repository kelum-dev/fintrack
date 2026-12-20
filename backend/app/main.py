from fastapi import APIRouter, FastAPI

from app.config import get_settings
from app.errors import add_error_handlers
from app.health.router import router as health_router
from app.request_log import add_request_logging, configure_logging

# Read the settings now, so a missing one stops the API here and not during a request.
get_settings()
configure_logging()

app = FastAPI(
    title="FinTrack API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
add_error_handlers(app)
add_request_logging(app)

# Every feature's router is included here, so every route starts with /api.
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)

app.include_router(api_router)
