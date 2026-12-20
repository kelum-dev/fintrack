from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Request, Response, status
from pydantic import EmailStr, Field

from app.auth import service
from app.auth.dependencies import LOGIN_COOKIE
from app.auth.passwords import MAX_LENGTH, MIN_LENGTH
from app.auth.tokens import TOKEN_LIFETIME, create_token
from app.config import Settings, SettingsDep
from app.database import SessionDep
from app.errors import ApiError, ErrorReply
from app.fields import RequestBody
from app.request_log import note_user
from app.users.models import User
from app.users.repository import EmailTaken
from app.users.schemas import Currency, UserReply

router = APIRouter(prefix="/auth", tags=["auth"])


class SignUpRequest(RequestBody):
    email: EmailStr
    password: Annotated[str, Field(min_length=MIN_LENGTH, max_length=MAX_LENGTH)]
    base_currency: Currency


class LoginRequest(RequestBody):
    # Not checked as an email, so that anything wrong gets the same reply as a wrong password.
    email: str
    password: str


def start_login(request: Request, response: Response, user: User, settings: Settings) -> None:
    token = create_token(user.id, settings.token_signing_key.get_secret_value(), datetime.now(UTC))
    response.set_cookie(
        LOGIN_COOKIE,
        token,
        max_age=int(TOKEN_LIFETIME.total_seconds()),
        path="/",
        # Scripts can't read it, it travels only over HTTPS, and most requests from other
        # websites leave it out.
        httponly=True,
        secure=True,
        samesite="lax",
    )
    note_user(request, user.id)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    responses={403: {"model": ErrorReply}, 409: {"model": ErrorReply}},
)
def register(
    body: SignUpRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> UserReply:
    """Create a User and log them in."""
    try:
        user = service.sign_up(
            session,
            email=body.email,
            password=body.password,
            base_currency=body.base_currency,
            sign_up_enabled=settings.sign_up_enabled,
        )
    except service.SignUpClosed:
        raise ApiError(403, "sign_up_closed", "Sign-up is turned off.") from None
    except service.PasswordRejected as error:
        raise ApiError(422, "invalid_input", error.message, fields=["password"]) from None
    except EmailTaken:
        raise ApiError(409, "email_taken", "This email is already registered.") from None
    start_login(request, response, user, settings)
    return UserReply.model_validate(user)


@router.post("/login", responses={401: {"model": ErrorReply}})
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> UserReply:
    """Log in, and receive the login cookie."""
    try:
        user = service.log_in(session, email=body.email, password=body.password)
    except service.LoginFailed:
        raise ApiError(401, "login_failed", "Incorrect email or password.") from None
    start_login(request, response, user, settings)
    return UserReply.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Remove the login cookie. A copy of the token kept elsewhere works until it expires."""
    response.delete_cookie(LOGIN_COOKIE, path="/", httponly=True, secure=True, samesite="lax")
