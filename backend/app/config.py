from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://tumpak:tumpak@localhost:5432/tumpak"
    redis_url: str = "redis://localhost:6379/0"
