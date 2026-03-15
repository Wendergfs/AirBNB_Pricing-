"""
Shared pytest fixtures for the Airbnb Smart Pricing test suite.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db

TEST_DATABASE_URL = "sqlite:///./test_airbnb.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    # Import all models so they are registered with Base
    from app.auth.models import UserDB          # noqa: F401
    from app.core.database import ListingDB, PredictionLog  # noqa: F401
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ── Reusable payloads ─────────────────────────────────────────────────────────

@pytest.fixture()
def valid_prediction_payload():
    return {
        "city": "New York",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 1.0,
        "accommodates": 4,
        "review_score": 4.7,
        "number_of_reviews": 50,
        "availability_365": 200,
    }


@pytest.fixture()
def valid_listing_payload():
    return {
        "city": "Paris",
        "neighbourhood": "Marais",
        "room_type": "Private room",
        "property_type": "Apartment",
        "bedrooms": 1,
        "bathrooms": 1.0,
        "accommodates": 2,
        "review_score": 4.5,
        "number_of_reviews": 30,
        "availability_365": 150,
        "actual_price": 95.0,
        "currency": "EUR",
    }


@pytest.fixture()
def auth_headers(client):
    """Register + login a test user and return auth headers."""
    client.post("/api/v1/auth/register", json={
        "email": "fixture@test.com",
        "username": "fixtureuser",
        "password": "fixturepass123",
        "full_name": "Fixture User",
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": "fixture@test.com",
        "password": "fixturepass123",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client):
    """Register + promote admin and return auth headers."""
    from app.auth.models import UserDB, UserRole
    from tests.conftest import TestingSessionLocal

    # Register
    client.post("/api/v1/auth/register", json={
        "email": "admin_fixture@test.com",
        "username": "adminfixture",
        "password": "adminpass123",
        "full_name": "Admin Fixture",
    })
    # Promote to admin directly in DB
    db = TestingSessionLocal()
    try:
        user = db.query(UserDB).filter(UserDB.email == "admin_fixture@test.com").first()
        if user:
            user.role = UserRole.admin
            db.commit()
    finally:
        db.close()

    resp = client.post("/api/v1/auth/login", json={
        "email": "admin_fixture@test.com",
        "password": "adminpass123",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
