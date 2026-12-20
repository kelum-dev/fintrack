from fastapi import APIRouter

from app.auth.dependencies import CurrentUserDep
from app.database import SessionDep
from app.errors import ApiError, ErrorReply
from app.users import service
from app.users.schemas import UserChanges, UserReply

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def show_me(user: CurrentUserDep) -> UserReply:
    """Show the logged-in User."""
    return UserReply.model_validate(user)


@router.patch("/me", responses={409: {"model": ErrorReply}})
def change_me(body: UserChanges, user: CurrentUserDep, session: SessionDep) -> UserReply:
    """Change the base currency. Allowed only until you have an Account."""
    try:
        changed = service.change_base_currency(session, user.id, body.base_currency)
    except service.BaseCurrencyLocked:
        raise ApiError(
            409,
            "base_currency_locked",
            "The base currency can't change once you have an Account.",
        ) from None
    return UserReply.model_validate(changed)
