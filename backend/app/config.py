from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # An empty variable means unset, so compose can pass `${VAR:-}` for optional settings.
    model_config = SettingsConfigDict(env_ignore_empty=True)

    database_url: str = "postgresql://tumpak:tumpak@localhost:5432/tumpak"
    redis_url: str = "redis://localhost:6379/0"
    # Relative to where the API and worker start, which is `backend/` for both.
    storage_dir: Path = Path("storage")
    extractor: Literal["fake", "openrouter"] = "fake"
    openrouter_api_key: str | None = None
    # An OpenRouter model id such as `anthropic/claude-opus-5-5`; no default, so it's chosen.
    openrouter_model: str | None = None
    # USD per million tokens for the configured model, used to estimate each call's cost.
    # Unset means tokens are still recorded but the cost is left empty.
    llm_input_usd_per_mtok: Decimal | None = None
    llm_output_usd_per_mtok: Decimal | None = None
    # Signs login tokens. Unset means nobody can log in.
    jwt_secret: str | None = None
    # One workday; there are no refresh tokens.
    token_hours: int = 8
    # Unset means errors go to the logs only.
    sentry_dsn: str | None = None
    # The review screen's origin when it's hosted apart from the API, e.g.
    # https://tumpak.pages.dev. Unset means same-origin only (nginx proxies /api).
    cors_origin: str | None = None
