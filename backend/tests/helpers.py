from fastapi import FastAPI

from app.errors import add_error_handlers
from app.request_log import add_request_logging


def make_api() -> FastAPI:
    """An empty API with the real error replies and request log, for routes that fail on purpose."""
    api = FastAPI()
    add_error_handlers(api)
    add_request_logging(api)
    return api
