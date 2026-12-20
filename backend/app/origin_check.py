"""Refuse changes asked for by a page from another website, which could borrow the login cookie.

Browsers add an Origin header to requests that change data, naming the site whose page sent
them, and a page's script can't change it. The check applies to every route through the app's
own dependencies, so a new feature can't forget it.
"""

from fastapi import Request

from app.config import SettingsDep
from app.errors import ApiError

# Methods that only read. They never change data, so another website gains nothing by sending them.
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def check_origin(request: Request, settings: SettingsDep) -> None:
    if request.method in SAFE_METHODS:
        return
    origin = request.headers.get("origin")
    # Programs such as curl send no Origin. They have no victim's cookie to borrow.
    if origin is None:
        return
    # The whole origin must match exactly: https://localhost:8000.evil.example starts with an
    # allowed one. "null", sent by sandboxed pages, is never on the list.
    if origin not in settings.allowed_origins:
        raise ApiError(
            403,
            "origin_not_allowed",
            "Changes can't be requested from this website's pages.",
        )
