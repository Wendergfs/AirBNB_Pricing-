"""
Tests for /api/v1/predict  endpoints.
"""
import pytest


class TestPredictionEndpoint:
    def test_predict_returns_200(self, client, valid_prediction_payload):
        resp = client.post("/api/v1/predict/", json=valid_prediction_payload)
        assert resp.status_code == 200

    def test_predict_response_schema(self, client, valid_prediction_payload):
        resp = client.post("/api/v1/predict/", json=valid_prediction_payload)
        data = resp.json()
        required_keys = [
            "predicted_price_usd",
            "predicted_price_local",
            "currency",
            "city",
            "room_type",
            "confidence_interval",
            "market_position",
            "similar_listings_avg",
        ]
        for key in required_keys:
            assert key in data, f"Missing key: {key}"

    def test_predicted_price_positive(self, client, valid_prediction_payload):
        resp = client.post("/api/v1/predict/", json=valid_prediction_payload)
        data = resp.json()
        assert data["predicted_price_usd"] > 0
        assert data["predicted_price_local"] > 0

    def test_confidence_interval_ordering(self, client, valid_prediction_payload):
        resp = client.post("/api/v1/predict/", json=valid_prediction_payload)
        ci = resp.json()["confidence_interval"]
        assert ci["low"] < ci["high"]
        assert ci["low"] > 0

    def test_market_position_valid_value(self, client, valid_prediction_payload):
        resp = client.post("/api/v1/predict/", json=valid_prediction_payload)
        position = resp.json()["market_position"]
        assert position in ("below_market", "at_market", "above_market")

    def test_currency_matches_city(self, client):
        payload = {
            "city": "London",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.5,
            "number_of_reviews": 20,
            "availability_365": 180,
        }
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.json()["currency"] == "GBP"

    def test_private_room_cheaper_than_entire_home(self, client):
        base = {
            "city": "Berlin",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.5,
            "number_of_reviews": 15,
            "availability_365": 200,
        }
        entire = client.post("/api/v1/predict/", json={**base, "room_type": "Entire home/apt"}).json()
        private = client.post("/api/v1/predict/", json={**base, "room_type": "Private room"}).json()
        assert entire["predicted_price_usd"] > private["predicted_price_usd"]

    def test_more_bedrooms_higher_price(self, client):
        base = {
            "city": "New York",
            "room_type": "Entire home/apt",
            "bathrooms": 1.0,
            "accommodates": 4,
            "review_score": 4.5,
            "number_of_reviews": 30,
            "availability_365": 200,
        }
        one_bed = client.post("/api/v1/predict/", json={**base, "bedrooms": 1}).json()
        three_bed = client.post("/api/v1/predict/", json={**base, "bedrooms": 3}).json()
        assert three_bed["predicted_price_usd"] > one_bed["predicted_price_usd"]

    def test_invalid_city_returns_422(self, client):
        payload = {
            "city": "Atlantis",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.0,
            "number_of_reviews": 10,
            "availability_365": 180,
        }
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.status_code == 422

    def test_invalid_review_score_returns_422(self, client, valid_prediction_payload):
        payload = {**valid_prediction_payload, "review_score": 6.0}
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.status_code == 422

    def test_negative_bedrooms_returns_422(self, client, valid_prediction_payload):
        payload = {**valid_prediction_payload, "bedrooms": -1}
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.status_code == 422

    def test_list_cities(self, client):
        resp = client.get("/api/v1/predict/cities")
        assert resp.status_code == 200
        cities = resp.json()
        assert isinstance(cities, list)
        assert len(cities) > 0
        assert "city" in cities[0]
        assert "currency" in cities[0]

    def test_list_room_types(self, client):
        resp = client.get("/api/v1/predict/room-types")
        assert resp.status_code == 200
        room_types = resp.json()
        assert len(room_types) >= 4
