from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer

from app.core.config import settings
from app.core.middleware import JWTAuthMiddleware
from app.database import Base, engine
from app.models import user  
from app.models import dataset  # register Dataset table
from app.routers import auth, datasets

# Create all database tables on startup (safe to run multiple times)
Base.metadata.create_all(bind=engine)

# OAuth2 scheme for Swagger UI authorization
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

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
                "- Get user info: `GET /auth/me` (requires auth)\n"
                "- Root endpoint: `GET /` (requires auth)",
    version="0.1.0",
    security=[{"BearerAuth": {}}],
    openapi_tags=[
        {"name": "Authentication", "description": "User authentication endpoints"},
        {"name": "Health", "description": "Health check endpoints"},
        {"name": "Root", "description": "Root endpoint"},
    ],
)

# Configure OpenAPI security scheme for Swagger UI
@app.on_event("startup")
def configure_openapi():
    if app.openapi_schema:
        return
    
    openapi_schema = app.openapi()
    
    # Add security schemes while preserving existing components (like schemas)
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token in the format: Bearer <token>"
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema

# Allow the React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add JWT authentication middleware
app.add_middleware(JWTAuthMiddleware)

# Register routers
app.include_router(auth.router)
app.include_router(datasets.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Simple liveness check — returns 200 if the server is up."""
    return {"status": "ok"}


@app.get("/", tags=["Root"])
def root():
    """Root endpoint - returns API information."""
    return {
        "message": "Welcome to DataSentinel API",
        "version": "0.1.0",
        "docs": "/docs"
    }
