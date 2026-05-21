import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://app:app@postgres:5432/app",
    )
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    redis_queue_key: str = os.getenv("REDIS_QUEUE_KEY", "reports:queue")
    reports_dir: str = os.getenv("REPORTS_DIR", "/app/storage/reports")
    max_attempts: int = int(os.getenv("MAX_ATTEMPTS", "3"))
    worker_block_timeout: int = int(os.getenv("WORKER_BLOCK_TIMEOUT", "5"))

    class Config:
        env_file = ".env"


settings = Settings()
