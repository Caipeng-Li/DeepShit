from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://deepshit:deepshit@localhost:5432/deepshit"
    redis_url: str = "redis://localhost:6379/0"
    debug: bool = True

    model_config = {"env_prefix": "DEEPSHIT_"}


settings = Settings()
