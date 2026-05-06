from sqlalchemy import text


def test_admin_can_view_overview_and_update_users(client, admin_headers, host_headers):
    overview_response = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview_response.status_code == 200
    assert "kpis" in overview_response.json()

    users_response = client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_response.status_code == 200
    users = users_response.json()
    host_user = next(item for item in users if item["email"] == "host@test.com")

    update_response = client.patch(
        f"/api/v1/admin/users/{host_user['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["is_active"] is False

    role_response = client.patch(
        f"/api/v1/admin/users/{host_user['id']}",
        json={"role": "investor", "is_active": True},
        headers=admin_headers,
    )
    assert role_response.status_code == 200
    assert role_response.json()["role"] == "investor"
    assert role_response.json()["is_active"] is True

    host_again = client.patch(
        f"/api/v1/admin/users/{host_user['id']}",
        json={"role": "host"},
        headers=admin_headers,
    )
    assert host_again.status_code == 200
    assert host_again.json()["role"] == "host"


def test_admin_overview_handles_legacy_rows(client, db, admin_headers):
    db.execute(text("UPDATE users SET role = 'user' WHERE email = 'host@test.com'"))
    db.commit()

    overview_response = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview_response.status_code == 200
    assert "recent_predictions" in overview_response.json()

    users_response = client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_response.status_code == 200
