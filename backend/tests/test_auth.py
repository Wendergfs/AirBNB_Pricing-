"""
Tests for /api/v1/auth  endpoints.
"""
import pytest


@pytest.fixture()
def user_payload():
    return {
        "email": "test@example.com",
        "username": "testuser",
        "password": "securepass123",
        "full_name": "Test User",
    }


@pytest.fixture()
def admin_payload():
    return {
        "email": "admin@example.com",
        "username": "adminuser",
        "password": "adminpass123",
        "full_name": "Admin User",
    }


class TestRegister:
    def test_register_returns_201(self, client, user_payload):
        resp = client.post("/api/v1/auth/register", json=user_payload)
        assert resp.status_code == 201

    def test_register_returns_token_and_user(self, client, user_payload):
        data = client.post("/api/v1/auth/register", json={**user_payload, "email": "r1@test.com", "username": "ru1"}).json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == "r1@test.com"

    def test_register_duplicate_email_400(self, client, user_payload):
        client.post("/api/v1/auth/register", json={**user_payload, "email": "dup@test.com", "username": "dup1"})
        resp = client.post("/api/v1/auth/register", json={**user_payload, "email": "dup@test.com", "username": "dup2"})
        assert resp.status_code == 400

    def test_register_duplicate_username_400(self, client, user_payload):
        client.post("/api/v1/auth/register", json={**user_payload, "email": "uniq1@test.com", "username": "dupname"})
        resp = client.post("/api/v1/auth/register", json={**user_payload, "email": "uniq2@test.com", "username": "dupname"})
        assert resp.status_code == 400

    def test_register_default_role_is_user(self, client, user_payload):
        data = client.post("/api/v1/auth/register", json={**user_payload, "email": "role@test.com", "username": "roleuser"}).json()
        assert data["user"]["role"] == "user"

    def test_register_short_password_422(self, client, user_payload):
        resp = client.post("/api/v1/auth/register", json={**user_payload, "password": "123"})
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, user_payload):
        client.post("/api/v1/auth/register", json={**user_payload, "email": "login@test.com", "username": "loginuser"})
        resp = client.post("/api/v1/auth/login", json={"email": "login@test.com", "password": user_payload["password"]})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_login_wrong_password_401(self, client, user_payload):
        client.post("/api/v1/auth/register", json={**user_payload, "email": "wp@test.com", "username": "wpuser"})
        resp = client.post("/api/v1/auth/login", json={"email": "wp@test.com", "password": "wrongpass"})
        assert resp.status_code == 401

    def test_login_unknown_email_401(self, client):
        resp = client.post("/api/v1/auth/login", json={"email": "nobody@test.com", "password": "pass"})
        assert resp.status_code == 401

    def test_login_returns_user_profile(self, client, user_payload):
        client.post("/api/v1/auth/register", json={**user_payload, "email": "prof@test.com", "username": "profuser"})
        data = client.post("/api/v1/auth/login", json={"email": "prof@test.com", "password": user_payload["password"]}).json()
        assert data["user"]["username"] == "profuser"
        assert data["user"]["is_active"] is True


class TestMe:
    def _get_token(self, client, email="me@test.com", username="meuser"):
        client.post("/api/v1/auth/register", json={"email": email, "username": username, "password": "pass123456"})
        data = client.post("/api/v1/auth/login", json={"email": email, "password": "pass123456"}).json()
        return data["access_token"]

    def test_me_with_valid_token(self, client):
        token = self._get_token(client, "me2@test.com", "meuser2")
        resp  = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "me2@test.com"

    def test_me_without_token_401(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_me_invalid_token_401(self, client):
        resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert resp.status_code == 401


class TestLogout:
    def test_logout_returns_200(self, client):
        resp = client.post("/api/v1/auth/logout")
        assert resp.status_code == 200
        assert "message" in resp.json()
