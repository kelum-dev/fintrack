from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie

from app.auth.tokens import read_token
from app.config import SettingsDep
from app.database import SessionDep
from app.errors import ApiError
from app.request_log import note_user
from app.users.models import User
from app.users.repository import get_user

LOGIN_COOKIE = "fintrack_login"

# Describes the cookie in /api/docs. auto_error=False lets get_current_user give our own reply.
login_cookie = APIKeyCookie(name=LOGIN_COOKIE, auto_error=False)


def get_current_user(
    request: Request,
    token: Annotated[str | None, Depends(login_cookie)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    """The logged-in User, or a 401 reply. A route that needs a login asks for CurrentUserDep."""
    user_id = read_token(token, settings.token_signing_key.get_secret_value()) if token else None
    # A valid token can outlive its User, so the User must still exist.
    user = get_user(session, user_id) if user_id is not None else None
    if user is None:
        raise ApiError(401, "not_logged_in", "Log in to continue.")
    note_user(request, user.id)
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
