import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestJWTMiddleware:
    """Tests for JWT middleware protection of non-auth endpoints."""

    def test_health_endpoint_works_without_token(self):
        """Health endpoint should be accessible without authentication."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_auth_signup_endpoint_works_without_token(self):
        """Signup endpoint should be accessible without authentication."""
        response = client.post(
            "/auth/signup",
            json={
                "email": "test@example.com",
                "password": "password123",
                "user_type": "normal",
            },
        )
        # May succeed or fail depending on if user exists, but should not be 401
        assert response.status_code != 401

    def test_auth_login_endpoint_works_without_token(self):
        """Login endpoint should be accessible without authentication."""
        # First create a user
        client.post(
            "/auth/signup",
            json={
                "email": "loginuser@example.com",
                "password": "password123",
                "user_type": "normal",
            },
        )
        # Then try to login
        response = client.post(
            "/auth/login",
            json={"email": "loginuser@example.com", "password": "password123"},
        )
        assert response.status_code != 401

    def test_auth_me_endpoint_requires_token(self):
        """Me endpoint should require authentication."""
        # The /auth/me endpoint is in /auth/* path, so middleware doesn't protect it
        # The endpoint uses get_current_user dependency which checks for authentication
        response = client.get("/auth/me")
        # Should return 401 Unauthorized when no token is provided
        assert response.status_code == 401
        assert "WWW-Authenticate" in response.headers
        assert response.headers["WWW-Authenticate"] == "Bearer"

    def test_protected_endpoint_requires_valid_token(self):
        """Protected endpoints should require a valid JWT token."""
        # Create a new app with the test endpoint
        from fastapi import APIRouter, FastAPI
        from app.core.middleware import JWTAuthMiddleware
        from app.core.dependencies import bearer_scheme
        from app.core.security import decode_access_token
        from app.database import get_db
        from app.models.user import User
        from fastapi.responses import JSONResponse
        from fastapi import status

        # Create a new app with the same middleware
        test_app = FastAPI()
        test_app.add_middleware(JWTAuthMiddleware)

        router = APIRouter()

        @router.get("/protected")
        def protected_endpoint():
            return {"message": "This is protected"}

        test_app.include_router(router)

        test_client = TestClient(test_app)

        response = test_client.get("/protected")
        assert response.status_code == 401
        assert "WWW-Authenticate" in response.headers
        assert response.headers["WWW-Authenticate"] == "Bearer"
        assert response.json()["detail"] == "Not authenticated"

    def test_protected_endpoint_with_invalid_token(self):
        """Protected endpoints should reject invalid tokens."""
        from fastapi import APIRouter, FastAPI
        from app.core.middleware import JWTAuthMiddleware

        test_app = FastAPI()
        test_app.add_middleware(JWTAuthMiddleware)

        router = APIRouter()

        @router.get("/protected2")
        def protected_endpoint2():
            return {"message": "This is protected"}

        test_app.include_router(router)

        test_client = TestClient(test_app)

        response = test_client.get(
            "/protected2",
            headers={"Authorization": "Bearer invalid_token_here"},
        )
        assert response.status_code == 401
        assert "WWW-Authenticate" in response.headers
        assert response.json()["detail"] == "Invalid or expired token"

    def test_protected_endpoint_with_valid_token(self, db_session):
        """Protected endpoints should accept valid JWT tokens."""
        import uuid
        from fastapi import APIRouter, FastAPI
        from app.core.middleware import JWTAuthMiddleware
        from app.database import get_db, engine
        from app.core.security import create_access_token
        from app.models.user import User
        from sqlalchemy.orm import sessionmaker

        # Create a unique email for this test
        unique_email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"

        # Create a test database session
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        test_app = FastAPI()
        test_app.add_middleware(JWTAuthMiddleware)

        # Override get_db dependency
        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        test_app.dependency_overrides[get_db] = override_get_db

        # Create a user in the test database
        db = TestingSessionLocal()
        test_user = User(
            email=unique_email,
            hashed_password="hashed_password",
            user_type="normal",
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)  # Refresh to get the user with all attributes
        db.close()

        # Create a token for this user
        token = create_access_token(subject=test_user.email)

        router = APIRouter()

        @router.get("/protected3")
        def protected_endpoint3():
            return {"message": "This is protected"}

        test_app.include_router(router)

        test_client = TestClient(test_app)

        response = test_client.get(
            "/protected3",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json() == {"message": "This is protected"}

    def test_auth_login_returns_valid_token(self):
        """Login should return a valid JWT token."""
        # Create user first
        client.post(
            "/auth/signup",
            json={
                "email": "tokenuser@example.com",
                "password": "password123",
                "user_type": "normal",
            },
        )
        # Login to get token
        response = client.post(
            "/auth/login",
            json={"email": "tokenuser@example.com", "password": "password123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["access_token"] is not None
