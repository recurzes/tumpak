from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://tumpak:tumpak@localhost:5432/tumpak"
    redis_url: str = "redis://localhost:6379/0"
    # Relative to where the API and worker start, which is `backend/` for both.
    storage_dir: Path = Path("storage")
    extractor: Literal["fake", "anthropic", "openai"] = "fake"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"
    openai_api_key: str | None = None
    openai_model: str | None = None
    # Shared secret n8n sends to /ingest/email. Temporary until the API key in branch 58.
    ingest_email_secret: str | None = None
