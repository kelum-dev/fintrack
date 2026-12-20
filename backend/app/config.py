from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Each field is read from the environment variable of the same name in capitals."""

    model_config = SettingsConfigDict(env_ignore_empty=True)

    postgres_host: str
    postgres_port: int
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    # Anyone who knows this key can write a login token for any User, so it must be hard to guess.
    token_signing_key: SecretStr = Field(min_length=32)
    # Turned off where nobody new should join, such as the public demo.
    sign_up_enabled: bool = True


@lru_cache
def get_settings() -> Settings:
    """Read the settings once, or stop the program and name each one that is wrong."""
    try:
        return Settings()
    except ValidationError as error:
        # Pydantic's own message can include the values, and one of them is the password.
        problems = [f"  {str(item['loc'][0]).upper()}: {item['msg']}" for item in error.errors()]
        message = "\n".join(["FinTrack can't start. Fix these settings:", *problems])
        raise SystemExit(message) from None


SettingsDep = Annotated[Settings, Depends(get_settings)]
