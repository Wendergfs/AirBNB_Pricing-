"""
Tests for /api/v1/listings  CRUD endpoints.
"""
import pytest


class TestListingsCRUD:
    def test_create_listing_201(self, client, valid_listing_payload):
        resp = client.post("/api/v1/listings/", json=valid_listing_payload)
        assert resp.status_code == 201

    def test_create_listing_schema(self, client, valid_listing_payload):
        data = client.post("/api/v1/listings/", json=valid_listing_payload).json()
        assert "id" in data
        assert data["city"] == valid_listing_payload["city"]
        assert data["actual_price"] == valid_listing_payload["actual_price"]

    def test_create_listing_has_predicted_price(self, client, valid_listing_payload):
        data = client.post("/api/v1/listings/", json=valid_listing_payload).json()
        assert data["predicted_price"] is not None
        assert data["predicted_price"] > 0

    def test_get_listings_200(self, client):
        resp = client.get("/api/v1/listings/")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_listing_by_id(self, client, valid_listing_payload):
        created = client.post("/api/v1/listings/", json=valid_listing_payload).json()
        listing_id = created["id"]
        resp = client.get(f"/api/v1/listings/{listing_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == listing_id

    def test_get_nonexistent_listing_404(self, client):
        resp = client.get("/api/v1/listings/999999")
        assert resp.status_code == 404

    def test_filter_by_city(self, client, valid_listing_payload):
        client.post("/api/v1/listings/", json=valid_listing_payload)
        resp = client.get(f"/api/v1/listings/?city={valid_listing_payload['city']}")
        data = resp.json()
        assert all(d["city"] == valid_listing_payload["city"] for d in data)

    def test_filter_by_room_type(self, client, valid_listing_payload):
        client.post("/api/v1/listings/", json=valid_listing_payload)
        resp = client.get(f"/api/v1/listings/?room_type={valid_listing_payload['room_type']}")
        data = resp.json()
        assert all(d["room_type"] == valid_listing_payload["room_type"] for d in data)

    def test_delete_listing(self, client, valid_listing_payload):
        created = client.post("/api/v1/listings/", json=valid_listing_payload).json()
        listing_id = created["id"]
        del_resp = client.delete(f"/api/v1/listings/{listing_id}")
        assert del_resp.status_code == 204
        get_resp = client.get(f"/api/v1/listings/{listing_id}")
        assert get_resp.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        resp = client.delete("/api/v1/listings/999999")
        assert resp.status_code == 404

    def test_pagination_skip_limit(self, client, valid_listing_payload):
        # Create 5 listings
        for _ in range(5):
            client.post("/api/v1/listings/", json=valid_listing_payload)
        resp = client.get("/api/v1/listings/?skip=0&limit=2")
        assert len(resp.json()) <= 2

    def test_price_range_filter(self, client, valid_listing_payload):
        client.post("/api/v1/listings/", json=valid_listing_payload)
        resp = client.get("/api/v1/listings/?min_price=50&max_price=200")
        data = resp.json()
        for d in data:
            assert 50 <= d["actual_price"] <= 200
