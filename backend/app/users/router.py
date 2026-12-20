from fastapi import APIRouter

from app.auth.dependencies import CurrentUserDep
from app.users.schemas import UserReply

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def show_me(user: CurrentUserDep) -> UserReply:
    """Show the logged-in User."""
    return UserReply.model_validate(user)
