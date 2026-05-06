from app.models.domain import NotificationDB, NotificationSeverity


def test_register_host_and_login(client):
    payload = {
        "email": "host@example.com",
        "username": "hostalpha",
        "password": "StrongPass123",
        "full_name": "Host Alpha",
        "role_preference": "host",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json()["user"]["role"] == "host"

    login_response = client.post("/api/v1/auth/login", json={"email": payload["email"], "password": payload["password"]})
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_register_invalid_admin_code(client):
    payload = {
        "email": "badadmin@example.com",
        "username": "badadmin",
        "password": "StrongPass123",
        "full_name": "Bad Admin",
        "role_preference": "host",
        "admin_invite_code": "WRONG",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400


def test_me_requires_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_profile_fetch_with_token(client, host_headers):
    response = client.get("/api/v1/auth/me", headers=host_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "host@test.com"


def test_profile_update_with_token(client, host_headers):
    response = client.patch("/api/v1/auth/me", json={"full_name": "Updated Host", "company": "StaySense"}, headers=host_headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Host"
    assert response.json()["company"] == "StaySense"


def test_notifications_list_and_mark_read(client, db, host_headers):
    notification = NotificationDB(
        user_id=1,
        title="Price alert",
        message="Review your Manhattan pricing window.",
        severity=NotificationSeverity.info,
        category="pricing",
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    list_response = client.get("/api/v1/auth/notifications", headers=host_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["is_read"] is False

    read_response = client.patch(f"/api/v1/auth/notifications/{notification.id}/read", headers=host_headers)
    assert read_response.status_code == 200
    assert read_response.json()["is_read"] is True

    read_all_response = client.post("/api/v1/auth/notifications/read-all", headers=host_headers)
    assert read_all_response.status_code == 200
