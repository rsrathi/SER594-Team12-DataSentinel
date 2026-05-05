from pathlib import Path

from pydantic_settings import BaseSettings

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    DATABASE_URL: str

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24

    CHROMA_DB_DIR: str = "/data/chroma"
    CHROMA_HOST: str = ""
    CHROMA_PORT: int = 8001

    UPLOAD_DIR: str = "/data/uploads"

    # LLM provider — swap to any key in _PROVIDER_MAP in services/llm.py
    LLM_PROVIDER: str = "groq"

    # Groq LLM (free tier — https://console.groq.com)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # App
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = str(ENV_FILE)
        extra = "ignore"


settings = Settings()
