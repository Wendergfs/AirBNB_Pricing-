import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_staysense.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def disable_external_text_llm(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "OLLAMA_TEXT_MODEL", "")


@pytest.fixture()
def db():
    from app.auth.models import UserDB  # noqa: F401
    from app.models.domain import NotificationDB, PredictionLog, PropertyDB  # noqa: F401

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(client, *, role="host", email="user@test.com", username="userone", admin=False):
    payload = {
        "email": email,
        "username": username,
        "password": "StrongPass123",
        "full_name": "Test User",
        "company": "StaySense Labs",
        "role_preference": role,
    }
    if admin:
        payload["admin_invite_code"] = "ADMIN2026"
    register_response = client.post("/api/v1/auth/register", json=payload)
    assert register_response.status_code == 201
    login_response = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def host_headers(client):
    return register_and_login(client, role="host", email="host@test.com", username="hostuser")


@pytest.fixture()
def investor_headers(client):
    return register_and_login(client, role="investor", email="invest@test.com", username="investor")


@pytest.fixture()
def admin_headers(client):
    return register_and_login(client, role="host", email="admin@test.com", username="adminuser", admin=True)
