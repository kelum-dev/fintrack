"""One JSON log line per request, holding only details that are safe to keep.

The line never holds the full address, the request body, headers or an error's message, because
those can contain passwords, cookies, emails, amounts, descriptions or search text.
"""

import json
import logging
import sys
import time
import traceback
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import IO, Any

from fastapi import FastAPI, Request, Response
from fastapi.routing import iter_route_contexts

from app.errors import unexpected_error_response

logger = logging.getLogger("app.requests")

# How many of the innermost steps of an unexpected error's traceback to log.
ERROR_FRAMES = 10


class JsonFormatter(logging.Formatter):
    """Write each record as one line of JSON, with its time in UTC."""

    def format(self, record: logging.LogRecord) -> str:
        line: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        line.update(getattr(record, "fields", {}))
        return json.dumps(line)


def json_handler(stream: IO[str]) -> logging.Handler:
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    return handler


def drop_record(record: logging.LogRecord) -> bool:
    return False


def configure_logging() -> None:
    """Send our logs to standard output as JSON, and turn off Uvicorn's line for each request."""
    app_logger = logging.getLogger("app")
    app_logger.handlers = [json_handler(sys.stdout)]
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False

    # Uvicorn's line holds the full address. A filter is used because Uvicorn may set up its
    # logging after this runs, which re-enables a disabled logger but keeps its filters.
    access_logger = logging.getLogger("uvicorn.access")
    if drop_record not in access_logger.filters:
        access_logger.addFilter(drop_record)


def note_user(request: Request, user_id: int) -> None:
    """Record who is logged in, for this request's log line."""
    request.state.user_id = user_id


def route_pattern(request: Request) -> str | None:
    """The route that matched, such as /api/accounts/{id}, or None for an unknown address."""
    endpoint = request.scope.get("endpoint")
    if endpoint is None:
        return None
    # The matched route knows only its own router's part of the path, without the prefixes of
    # the routers that include it. This finds its full path among every route of the app.
    for context in iter_route_contexts(request.app.routes):
        if context.endpoint is endpoint and context.path_regex.match(request.url.path):
            path: str | None = context.path
            return path
    return None


def describe_error(error: Exception) -> dict[str, Any]:
    """Where an error happened, without its message, which can contain submitted values."""
    frames = traceback.extract_tb(error.__traceback__)[-ERROR_FRAMES:]
    return {
        "type": type(error).__name__,
        "frames": [f"{frame.filename}:{frame.lineno} in {frame.name}" for frame in frames],
    }


def add_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_number = uuid.uuid4().hex
        started = time.perf_counter()
        error_details: dict[str, Any] | None = None
        try:
            response = await call_next(request)
        except Exception as error:
            response = unexpected_error_response(request)
            error_details = describe_error(error)

        fields: dict[str, Any] = {
            "method": request.method,
            "route": route_pattern(request),
            "status": response.status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            "request_number": request.state.request_number,
            "user_id": getattr(request.state, "user_id", None),
        }
        if error_details is not None:
            fields["error"] = error_details
        level = logging.ERROR if "error" in fields else logging.INFO
        logger.log(level, "request", extra={"fields": fields})
        return response
