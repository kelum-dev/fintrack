from fastapi import APIRouter, Depends, FastAPI

from app.accounts.router import router as accounts_router
from app.auth.router import router as auth_router
from app.categories.router import router as categories_router
from app.config import get_settings
from app.errors import ErrorReply, add_error_handlers
from app.health.router import router as health_router
from app.origin_check import check_origin
from app.request_log import add_request_logging, configure_logging
from app.transactions.router import router as transactions_router
from app.transfers.router import router as transfers_router
from app.users.router import router as users_router

# Read the settings now, so a missing one stops the API here and not during a request.
get_settings()
configure_logging()

app = FastAPI(
    title="FinTrack API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    # Replaces FastAPI's own description of invalid input, a shape this API never sends.
    responses={422: {"model": ErrorReply}},
    # Names each route after its function. The frontend's generated code uses these names.
    generate_unique_id_function=lambda route: route.name,
    # Runs before every route, including ones added later.
    dependencies=[Depends(check_origin)],
)
add_error_handlers(app)
add_request_logging(app)

# Every feature's router is included here, so every route starts with /api.
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(accounts_router)
api_router.include_router(categories_router)
api_router.include_router(transactions_router)
api_router.include_router(transfers_router)

app.include_router(api_router)
