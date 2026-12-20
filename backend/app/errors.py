"""The one shape every error reply has, and the code that gives each kind of error that shape."""

from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

# Where FastAPI found a value: the first part of each error's location, such as ("body", "amount").
VALUE_SOURCES = {"body", "query", "path", "header", "cookie"}

# Messages for errors that FastAPI raises itself. Any other status falls back to its standard name.
MESSAGES = {
    404: "Nothing exists at this address.",
    405: "This address doesn't accept this method.",
}


class ErrorReply(BaseModel):
    """What every error looks like. Programs read the code; people read the message."""

    code: str
    message: str
    request_number: str
    fields: list[str] | None = None


def errors(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """Describes the possible errors in /api/docs."""
    return {status: {"model": ErrorReply} for status in statuses}


class ApiError(Exception):
    """Raise this to refuse a request with a code and a message of your own."""

    def __init__(
        self, status: int, code: str, message: str, fields: list[str] | None = None
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields


def not_found() -> ApiError:
    """The same reply as an unknown address, so another User's things look like nothing at all."""
    return ApiError(404, "not_found", MESSAGES[404])


def error_response(
    request: Request,
    status: int,
    code: str,
    message: str,
    fields: list[str] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    reply = ErrorReply(
        code=code,
        message=message,
        request_number=request.state.request_number,
        fields=fields,
    )
    return JSONResponse(reply.model_dump(exclude_none=True), status_code=status, headers=headers)


def unexpected_error_response(request: Request) -> JSONResponse:
    """Say only that something went wrong. The details go to the log, never to the reply."""
    return error_response(request, 500, "internal_error", "Something went wrong on our side.")


def field_name(location: tuple[str | int, ...]) -> str:
    """Turn ("body", "items", 0, "amount") into "items.0.amount", and ("body",) into "body"."""
    if location[0] in VALUE_SOURCES and len(location) > 1:
        location = location[1:]
    return ".".join(str(part) for part in location)


async def handle_invalid_input(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    fields: list[str] = []
    for problem in error.errors():
        # A body that isn't JSON at all is located at the character where reading stopped.
        name = "body" if problem["type"] == "json_invalid" else field_name(problem["loc"])
        if name not in fields:
            fields.append(name)
    # FastAPI's own reply would include each value as it was sent, which could be a password.
    return error_response(request, 422, "invalid_input", "Some fields need fixing.", fields)


async def handle_http_exception(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, HTTPException)
    status = HTTPStatus(error.status_code)
    code = status.phrase.lower().replace(" ", "_").replace("-", "_")
    # The detail is left out, because it isn't written for the person reading the reply.
    message = MESSAGES.get(status, f"{status.phrase}.")
    return error_response(request, status, code, message, headers=error.headers)


async def handle_api_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, ApiError)
    return error_response(request, error.status, error.code, error.message, error.fields)


def add_error_handlers(app: FastAPI) -> None:
    """Unexpected errors are handled where each request is logged, in request_log."""
    app.add_exception_handler(RequestValidationError, handle_invalid_input)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(ApiError, handle_api_error)
