"""
Tests for /api/v1/admin  endpoints (admin role required).
"""
import pytest


class TestAdminStats:
    def test_stats_requires_auth(self, client):
        resp = client.get("/api/v1/admin/stats")
        assert resp.status_code == 401

    def test_stats_requires_admin(self, client, auth_headers):
        resp = client.get("/api/v1/admin/stats", headers=auth_headers)
        assert resp.status_code == 403

    def test_stats_accessible_by_admin(self, client, admin_headers):
        resp = client.get("/api/v1/admin/stats", headers=admin_headers)
        assert resp.status_code == 200

    def test_stats_schema(self, client, admin_headers):
        data = client.get("/api/v1/admin/stats", headers=admin_headers).json()
        assert "users" in data
        assert "listings" in data
        assert "predictions" in data
        assert "total" in data["users"]
        assert "active" in data["users"]
        assert "admins" in data["users"]
        assert "recent_signups_7d" in data["users"]

    def test_stats_counts_non_negative(self, client, admin_headers):
        data = client.get("/api/v1/admin/stats", headers=admin_headers).json()
        assert data["users"]["total"] >= 0
        assert data["users"]["active"] >= 0
        assert data["listings"]["total"] >= 0
        assert data["predictions"]["total"] >= 0


class TestAdminUsers:
    def test_list_users_requires_admin(self, client, auth_headers):
        resp = client.get("/api/v1/admin/users", headers=auth_headers)
        assert resp.status_code == 403

    def test_list_users_admin_ok(self, client, admin_headers):
        resp = client.get("/api/v1/admin/users", headers=admin_headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_list_users_includes_admin(self, client, admin_headers):
        data = client.get("/api/v1/admin/users", headers=admin_headers).json()
        roles = [u["role"] for u in data]
        assert "admin" in roles

    def test_update_user_role(self, client, admin_headers):
        # Create a regular user
        client.post("/api/v1/auth/register", json={
            "email": "promote@test.com",
            "username": "promoteuser",
            "password": "pass123456",
        })
        users = client.get("/api/v1/admin/users", headers=admin_headers).json()
        target = next((u for u in users if u["email"] == "promote@test.com"), None)
        assert target is not None

        resp = client.patch(
            f"/api/v1/admin/users/{target['id']}",
            json={"role": "admin"},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["role"] == "admin"

    def test_disable_user(self, client, admin_headers):
        client.post("/api/v1/auth/register", json={
            "email": "disable@test.com",
            "username": "disableuser",
            "password": "pass123456",
        })
        users = client.get("/api/v1/admin/users", headers=admin_headers).json()
        target = next((u for u in users if u["email"] == "disable@test.com"), None)
        assert target is not None

        resp = client.patch(
            f"/api/v1/admin/users/{target['id']}",
            json={"is_active": False},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False

    def test_delete_user(self, client, admin_headers):
        client.post("/api/v1/auth/register", json={
            "email": "todelete@test.com",
            "username": "todeleteuser",
            "password": "pass123456",
        })
        users = client.get("/api/v1/admin/users", headers=admin_headers).json()
        target = next((u for u in users if u["email"] == "todelete@test.com"), None)
        assert target is not None

        resp = client.delete(f"/api/v1/admin/users/{target['id']}", headers=admin_headers)
        assert resp.status_code == 204

        # Verify deleted
        users_after = client.get("/api/v1/admin/users", headers=admin_headers).json()
        assert not any(u["id"] == target["id"] for u in users_after)

    def test_delete_nonexistent_user_404(self, client, admin_headers):
        resp = client.delete("/api/v1/admin/users/999999", headers=admin_headers)
        assert resp.status_code == 404

    def test_update_nonexistent_user_404(self, client, admin_headers):
        resp = client.patch(
            "/api/v1/admin/users/999999",
            json={"role": "user"},
            headers=admin_headers,
        )
        assert resp.status_code == 404


class TestAdminPredictionLogs:
    def test_logs_requires_admin(self, client, auth_headers):
        resp = client.get("/api/v1/admin/prediction-logs", headers=auth_headers)
        assert resp.status_code == 403

    def test_logs_accessible_by_admin(self, client, admin_headers, valid_prediction_payload):
        # Generate a prediction first
        client.post("/api/v1/predict/", json=valid_prediction_payload)

        resp = client.get("/api/v1/admin/prediction-logs", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        if data:
            item = data[0]
            assert "id" in item
            assert "city" in item
            assert "predicted_price" in item
            assert "created_at" in item

    def test_logs_city_filter(self, client, admin_headers):
        resp = client.get(
            "/api/v1/admin/prediction-logs?city=Paris",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(l["city"] == "Paris" for l in data)
