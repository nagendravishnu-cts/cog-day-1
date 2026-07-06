"""
Test suite for the registration endpoint.
Run with: pytest test_registration.py -v
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from main import app, get_db
from database import Base
from models import User
from security import verify_password


# Use in-memory SQLite for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def test_db():
    """Create test database and yield session."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    TestSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        future=True,
    )
    
    async def override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
            finally:
                await session.close()
    
    app.dependency_overrides[get_db] = override_get_db
    
    yield TestSessionLocal
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def client(test_db):
    """Create test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_register_user_success(client):
    """Test successful user registration."""
    response = await client.post(
        "/register",
        json={
            "email": "john.doe@example.com",
            "password": "SecurePass123!",
            "first_name": "John",
            "last_name": "Doe",
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["message"] == "User registered successfully"
    assert data["user"]["email"] == "john.doe@example.com"
    assert data["user"]["first_name"] == "John"
    assert data["user"]["last_name"] == "Doe"
    assert data["user"]["is_active"] is True
    assert data["user"]["is_verified"] is False


@pytest.mark.asyncio
async def test_register_user_email_lowercase(client):
    """Test that email is normalized to lowercase."""
    response = await client.post(
        "/register",
        json={
            "email": "JOHN.DOE@EXAMPLE.COM",
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["email"] == "john.doe@example.com"


@pytest.mark.asyncio
async def test_register_user_duplicate_email(client):
    """Test registration with duplicate email returns 409."""
    # Register first user
    await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePass123!",
        },
    )
    
    # Try to register with same email
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "DifferentPass123!",
        },
    )
    
    assert response.status_code == 409
    data = response.json()
    assert data["detail"] == "Email already registered"


@pytest.mark.asyncio
async def test_register_user_weak_password_too_short(client):
    """Test password validation - too short."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "Short1!",
        },
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "password" in str(data)


@pytest.mark.asyncio
async def test_register_user_weak_password_no_uppercase(client):
    """Test password validation - no uppercase."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "weakpassword123!",
        },
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "uppercase" in str(data).lower()


@pytest.mark.asyncio
async def test_register_user_weak_password_no_lowercase(client):
    """Test password validation - no lowercase."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "WEAKPASSWORD123!",
        },
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "lowercase" in str(data).lower()


@pytest.mark.asyncio
async def test_register_user_weak_password_no_digit(client):
    """Test password validation - no digit."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "WeakPassword!",
        },
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "digit" in str(data).lower()


@pytest.mark.asyncio
async def test_register_user_invalid_email(client):
    """Test invalid email format."""
    response = await client.post(
        "/register",
        json={
            "email": "invalid-email",
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "email" in str(data).lower()


@pytest.mark.asyncio
async def test_register_user_optional_names(client):
    """Test registration without optional name fields."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePass123!",
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["first_name"] is None
    assert data["user"]["last_name"] is None


@pytest.mark.asyncio
async def test_register_user_name_whitespace_stripped(client):
    """Test that name whitespace is stripped."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePass123!",
            "first_name": "  John  ",
            "last_name": "  Doe  ",
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["first_name"] == "John"
    assert data["user"]["last_name"] == "Doe"


@pytest.mark.asyncio
async def test_register_user_empty_names(client):
    """Test registration with empty string names."""
    response = await client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePass123!",
            "first_name": "",
            "last_name": "",
        },
    )
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_health_check(client):
    """Test health check endpoint."""
    response = await client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_root_endpoint(client):
    """Test root endpoint."""
    response = await client.get("/")
    
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "endpoints" in data
