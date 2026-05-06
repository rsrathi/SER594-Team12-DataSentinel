from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.core.config import settings
from app.core.middleware import JWTAuthMiddleware, MetricsMiddleware
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models import audit_log, dataset, user  # register tables with SQLAlchemy
from app.models.user import User
from app.routers import audit_log, auth, datasets, docs, metrics

Base.metadata.create_all(bind=engine)


def ensure_existing_schema() -> None:
    """Add columns expected by current models when using create_all without migrations."""
    with engine.begin() as conn:
        inspector = inspect(conn)
        tables = set(inspector.get_table_names())

        if "audit_logs" in tables:
            columns = {column["name"] for column in inspector.get_columns("audit_logs")}
            if "summary" not in columns:
                conn.execute(text("ALTER TABLE audit_logs ADD COLUMN summary TEXT NOT NULL DEFAULT ''"))
            if "anomaly_json" not in columns:
                conn.execute(text("ALTER TABLE audit_logs ADD COLUMN anomaly_json TEXT NOT NULL DEFAULT ''"))

        if "datasets" in tables:
            columns = {column["name"] for column in inspector.get_columns("datasets")}
            if "original_filename" not in columns:
                conn.execute(text("ALTER TABLE datasets ADD COLUMN original_filename VARCHAR NOT NULL DEFAULT ''"))


ensure_existing_schema()


def seed_demo_user() -> None:
    """Create the demo account if it doesn't already exist."""
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == "test@example.com").first():
            db.add(User(
                email="test@example.com",
                hashed_password=hash_password("Test1234!"),
                user_type="normal",
            ))
            db.commit()
    finally:
        db.close()


seed_demo_user()

app = FastAPI(
    title="DataSentinel API",
    description="AI-powered data quality audit platform\n\n"
                "## Authentication\n"
                "1. First, login at `/auth/login` to get a JWT token\n"
                "2. Click the **Authorize** button below to add your token\n"
                "3. All non-auth endpoints will require authentication\n\n"
                "### Test Flow:\n"
                "- Sign up: `POST /auth/signup`\n"
                "- Login: `POST /auth/login`\n"
                "- Upload dataset: `POST /datasets/upload`\n"
                "- Ingest docs: `POST /docs/upload`\n"
                "- List datasets: `GET /datasets`\n"
                "- Validate expected vs uploaded schema: `POST /datasets/{dataset_id}/schema/validate`\n",
    version="0.2.0",
    security=[{"BearerAuth": {}}],
    openapi_tags=[
        {"name": "Authentication", "description": "User authentication endpoints"},
        {"name": "Datasets", "description": "CSV/Excel upload and schema inspection"},
        {"name": "Audit Log", "description": "User query audit history"},
        {"name": "Documentation", "description": "Documentation ingestion into ChromaDB"},
        {"name": "Query", "description": "Dataset question answering and SQL execution"},
        {"name": "Health", "description": "Health check endpoints"},
    ],
)

@app.on_event("startup")
def configure_openapi():
    if app.openapi_schema:
        return
    
    openapi_schema = app.openapi()
    
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Paste only the access_token value. Swagger adds the Bearer prefix automatically."
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.add_middleware(JWTAuthMiddleware)
# MetricsMiddleware is outermost — times the full request pipeline
app.add_middleware(MetricsMiddleware)

app.include_router(auth.router)
app.include_router(datasets.router)
app.include_router(audit_log.router)
app.include_router(docs.router)
app.include_router(metrics.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple liveness check — returns 200 if the server is up."""
    return {"status": "ok"}


@app.get("/", tags=["Health"])
def root():
    """Root endpoint - returns API information."""
    return {
        "message": "Welcome to DataSentinel API",
        "version": "0.2.0",
        "docs": "/docs"
    }
