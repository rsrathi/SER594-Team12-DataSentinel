import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid

from app.core.security import create_access_token
from app.database import Base, engine, get_db
from app.main import app
from app.models.user import User

# Create a separate test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    """Create test database tables."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session():
    """Create a database session for testing."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def valid_auth_token():
    """Create a valid JWT token for testing."""
    test_email = "testuser@example.com"
    token = create_access_token(subject=test_email)
    return token


@pytest.fixture
def test_user_email():
    """Return a test email for user creation."""
    return "middlewaretest@example.com"


@pytest.fixture
def client():
    """Create a test client with database override."""
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def isolated_client(monkeypatch):
    """Create a test client with routes and middleware using the test database."""
    import app.core.middleware as middleware

    monkeypatch.setattr(middleware, "SessionLocal", TestingSessionLocal)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_client(isolated_client):
    """Return an authenticated test client and headers for protected endpoints."""
    email = f"apiuser_{uuid.uuid4().hex[:8]}@example.com"
    response = isolated_client.post(
        "/auth/signup",
        json={"email": email, "password": "password123", "user_type": "normal"},
    )
    assert response.status_code == 201
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    return isolated_client, headers, email
