from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import Base, engine
from app.models import user  # noqa: F401 — must import models so SQLAlchemy registers them
from app.routers import auth

# Create all database tables on startup (safe to run multiple times)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="DataSentinel API",
    description="AI-powered data quality audit platform",
    version="0.1.0",
)

# Allow the React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple liveness check — returns 200 if the server is up."""
    return {"status": "ok"}
