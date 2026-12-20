"""The signed login token. It proves who is asking without the API keeping a list of logins."""

from datetime import datetime, timedelta

import jwt

TOKEN_LIFETIME = timedelta(hours=12)
ALGORITHM = "HS256"


def create_token(user_id: int, key: str, now: datetime) -> str:
    """Anyone can read a token's contents, so it holds only the User's id and when it expires."""
    contents = {"sub": str(user_id), "exp": now + TOKEN_LIFETIME}
    return jwt.encode(contents, key, algorithm=ALGORITHM)


def read_token(token: str, key: str) -> int | None:
    """The User's id, or None if the token is altered, expired, unsigned or malformed."""
    try:
        # Naming the one accepted algorithm stops a token that claims to need no signature.
        contents = jwt.decode(
            token, key, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
        )
        return int(contents["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
