from pathlib import Path

from pydantic_settings import BaseSettings

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24

    OPENAI_API_KEY: str = ""

    CHROMA_DB_DIR: str = "/data/chroma"
    CHROMA_HOST: str = ""
    CHROMA_PORT: int = 8001

    UPLOAD_DIR: str = "/data/uploads"

    # Anthropic LLM
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # ChromaDB
    CHROMA_DB_DIR: str = "/data/chroma"

    # App
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = str(ENV_FILE)
        extra = "ignore"


settings = Settings()
