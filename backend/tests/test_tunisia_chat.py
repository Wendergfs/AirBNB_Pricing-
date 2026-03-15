"""
Tests for Tunisia prediction endpoints and RAG chatbot.
"""
import pytest


@pytest.fixture()
def tunisia_payload():
    return {
        "city": "Djerba",
        "property_type": "Villa",
        "season": "High",
        "rooms": 3,
        "rating": 4.5,
        "reviews": 45,
        "occupancy_rate": 0.65,
        "amenities": ["Pool", "Sea View", "Wifi"],
    }


class TestTunisiaPrediction:
    def test_predict_returns_200(self, client, tunisia_payload):
        resp = client.post("/api/v1/tunisia/predict", json=tunisia_payload)
        assert resp.status_code == 200

    def test_predict_response_schema(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        required = [
            "predicted_price_tnd", "predicted_price_usd", "currency",
            "city", "property_type", "season",
            "confidence_interval", "market_position",
            "market_avg_tnd", "estimated_monthly_revenue_tnd",
        ]
        for k in required:
            assert k in data, f"Missing key: {k}"

    def test_currency_is_tnd(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        assert data["currency"] == "TND"

    def test_price_positive(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        assert data["predicted_price_tnd"] > 0
        assert data["predicted_price_usd"] > 0

    def test_usd_less_than_tnd(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        # 1 TND ≈ 0.32 USD so usd should be lower
        assert data["predicted_price_usd"] < data["predicted_price_tnd"]

    def test_confidence_interval_ordering(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        ci = data["confidence_interval"]
        assert ci["low"] < data["predicted_price_tnd"] < ci["high"]

    def test_market_position_valid(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        assert data["market_position"] in ("below_market", "at_market", "above_market")

    def test_revenue_estimate_positive(self, client, tunisia_payload):
        data = client.post("/api/v1/tunisia/predict", json=tunisia_payload).json()
        assert data["estimated_monthly_revenue_tnd"] > 0

    def test_high_season_more_expensive(self, client):
        base = {"city": "Sousse", "property_type": "Apartment",
                "rooms": 2, "rating": 4.2, "reviews": 20,
                "occupancy_rate": 0.55, "amenities": []}
        high = client.post("/api/v1/tunisia/predict", json={**base, "season": "High"}).json()
        low  = client.post("/api/v1/tunisia/predict", json={**base, "season": "Low"}).json()
        assert high["predicted_price_tnd"] > low["predicted_price_tnd"]

    def test_villa_more_expensive_than_studio(self, client):
        base = {"city": "Hammamet", "season": "Medium",
                "rooms": 2, "rating": 4.0, "reviews": 15,
                "occupancy_rate": 0.50, "amenities": []}
        villa  = client.post("/api/v1/tunisia/predict", json={**base, "property_type": "Villa"}).json()
        studio = client.post("/api/v1/tunisia/predict", json={**base, "property_type": "Studio"}).json()
        assert villa["predicted_price_tnd"] > studio["predicted_price_tnd"]

    def test_pool_amenity_increases_price(self, client):
        base = {"city": "Mahdia", "property_type": "Apartment", "season": "Medium",
                "rooms": 2, "rating": 4.0, "reviews": 10, "occupancy_rate": 0.50}
        no_pool   = client.post("/api/v1/tunisia/predict", json={**base, "amenities": []}).json()
        with_pool = client.post("/api/v1/tunisia/predict", json={**base, "amenities": ["Pool"]}).json()
        assert with_pool["predicted_price_tnd"] > no_pool["predicted_price_tnd"]

    def test_all_13_cities_predict(self, client):
        cities = ["Ariana","Bizerte","Djerba","Gabes","Hammamet",
                  "Kelibia","La Marsa","Mahdia","Monastir","Nabeul",
                  "Sfax","Sousse","Tunis"]
        for city in cities:
            resp = client.post("/api/v1/tunisia/predict", json={
                "city": city, "property_type": "Apartment", "season": "Medium",
                "rooms": 2, "rating": 4.0, "reviews": 10, "occupancy_rate": 0.54, "amenities": [],
            })
            assert resp.status_code == 200, f"Failed for {city}"
            assert resp.json()["predicted_price_tnd"] > 0


class TestTunisiaAnalytics:
    def test_cities_list(self, client):
        resp = client.get("/api/v1/tunisia/cities")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 13
        assert all(d["currency"] == "TND" for d in data)

    def test_property_types(self, client):
        resp = client.get("/api/v1/tunisia/property-types")
        assert resp.status_code == 200
        assert len(resp.json()) == 5

    def test_seasons(self, client):
        resp = client.get("/api/v1/tunisia/seasons")
        assert resp.status_code == 200
        assert set(resp.json()) == {"High", "Medium", "Low"}

    def test_amenities_list(self, client):
        resp = client.get("/api/v1/tunisia/amenities")
        assert resp.status_code == 200
        assert len(resp.json()) == 10

    def test_market_overview(self, client):
        resp = client.get("/api/v1/tunisia/market-overview")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_listings" in data
        assert data["currency"] == "TND"
        assert data["cities_covered"] == 13

    def test_season_analysis(self, client):
        resp = client.get("/api/v1/tunisia/season-analysis")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 3
        seasons = {d["season"] for d in data}
        assert seasons == {"High", "Medium", "Low"}

    def test_season_ordering(self, client):
        data = client.get("/api/v1/tunisia/season-analysis").json()
        prices = {d["season"]: d["avg_price"] for d in data}
        assert prices["High"] > prices["Medium"] > prices["Low"]

    def test_amenity_impact(self, client):
        resp = client.get("/api/v1/tunisia/amenity-impact")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 10
        # Pool should have highest premium
        assert data[0]["amenity"] == "Pool"
        assert data[0]["price_premium_pct"] > 0


class TestChatbot:
    def test_message_returns_200(self, client):
        resp = client.post("/api/v1/chat/message", json={"message": "What is the average price in Djerba?"})
        assert resp.status_code == 200

    def test_message_response_schema(self, client):
        data = client.post("/api/v1/chat/message", json={"message": "Tell me about Tunisia pricing"}).json()
        assert "session_id" in data
        assert "answer" in data
        assert "sources" in data
        assert "turn" in data

    def test_message_not_empty(self, client):
        data = client.post("/api/v1/chat/message", json={"message": "Hello"}).json()
        assert len(data["answer"]) > 10

    def test_empty_message_400(self, client):
        resp = client.post("/api/v1/chat/message", json={"message": "   "})
        assert resp.status_code == 400

    def test_session_continuity(self, client):
        first  = client.post("/api/v1/chat/message", json={"message": "Tell me about Djerba"}).json()
        sid    = first["session_id"]
        second = client.post("/api/v1/chat/message", json={"message": "What about the High season there?", "session_id": sid}).json()
        assert second["session_id"] == sid
        assert second["turn"] == 2

    def test_suggestions_returned(self, client):
        resp = client.get("/api/v1/chat/suggestions")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 5
        assert all("question" in s and "category" in s for s in data)

    def test_clear_session(self, client):
        first = client.post("/api/v1/chat/message", json={"message": "Hello"}).json()
        sid   = first["session_id"]
        resp  = client.delete(f"/api/v1/chat/session/{sid}")
        assert resp.status_code == 200
