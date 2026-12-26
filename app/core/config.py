from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    DATABASE_URL: str

    JWT_SECRET_KEY: str

    WEBHOOK_SECRET: str

    REDIS_URL: str = "redis://localhost:6379/0"

    EVAL_MODE: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
EVAL_MODE: bool = False


