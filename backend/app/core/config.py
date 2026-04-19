from pathlib import Path

from pydantic_settings import BaseSettings

# Resolve .env from the project root (two levels up from this file)
# backend/app/core/config.py -> backend/app/core -> backend/app -> backend -> project root
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # App
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = str(ENV_FILE)
        extra = "ignore"  # ignore extra env vars like ANTHROPIC_API_KEY etc.


settings = Settings()
