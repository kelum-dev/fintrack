from functools import lru_cache
from typing import Annotated, Any
from urllib.parse import urlsplit

from fastapi import Depends
from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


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
    # Websites whose pages may ask for changes, separated by commas. The default is the address of
    # the local API, so that /api/docs can still make changes.
    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:8000"]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def read_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = [part.strip() for part in value.split(",") if part.strip()]
        if isinstance(value, list):
            return [as_origin(part) for part in value]
        return value


def as_origin(text: str) -> str:
    """Check that text is an origin as browsers send it, such as https://fintrack.example:8443.

    Browsers send the scheme and host in lowercase, with no path and no trailing slash. An entry
    with either would never match, and every change from a browser would be refused.
    """
    origin = text.lower()
    parts = urlsplit(origin)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or origin != (f"{parts.scheme}://{parts.netloc}")
    ):
        raise ValueError("each entry must look like https://fintrack.example, with no path or /")
    return origin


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
