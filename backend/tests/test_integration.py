"""
tests/test_integration.py — End-to-end integration tests.

These tests exercise the full request → predictor → response pipeline and
verify that the BI dashboard endpoints produce internally consistent data.
"""
import pytest


class TestFullPredictionPipeline:
    """Test the full flow: form input → API → response → consistency."""

    def test_full_prediction_flow_new_york(self, client):
        payload = {
            "city": "New York",
            "room_type": "Entire home/apt",
            "bedrooms": 2,
            "bathrooms": 1.0,
            "accommodates": 4,
            "review_score": 4.8,
            "number_of_reviews": 80,
            "availability_365": 220,
        }
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.status_code == 200
        data = resp.json()

        # Basic sanity
        assert data["city"] == "New York"
        assert data["currency"] == "USD"
        assert data["predicted_price_usd"] > 0

        # For USD city, local == usd
        assert abs(data["predicted_price_local"] - data["predicted_price_usd"]) < 1.0

        # CI makes sense
        ci = data["confidence_interval"]
        assert ci["low"] < data["predicted_price_usd"] < ci["high"]

        # Market context
        assert data["similar_listings_avg"] > 0
        assert data["market_position"] in ("below_market", "at_market", "above_market")

    def test_full_prediction_flow_euro_city(self, client):
        payload = {
            "city": "Paris",
            "room_type": "Private room",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.5,
            "number_of_reviews": 30,
            "availability_365": 180,
        }
        data = client.post("/api/v1/predict/", json=payload).json()
        # EUR city: local price != usd price
        assert data["currency"] == "EUR"
        assert data["predicted_price_local"] != data["predicted_price_usd"]
        # EUR rate ~1.08 so local should be less than USD
        assert data["predicted_price_local"] < data["predicted_price_usd"]

    def test_prediction_then_listing_creation(self, client):
        """Predict a price, then store a listing and verify predicted_price is set."""
        pred_payload = {
            "city": "Berlin",
            "room_type": "Private room",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.3,
            "number_of_reviews": 20,
            "availability_365": 150,
        }
        pred = client.post("/api/v1/predict/", json=pred_payload).json()
        pred_price = pred["predicted_price_usd"]

        listing_payload = {
            **pred_payload,
            "actual_price": 85.0,
            "currency": "EUR",
        }
        created = client.post("/api/v1/listings/", json=listing_payload).json()
        assert created["predicted_price"] is not None
        # Predicted price from listing endpoint should be close to standalone prediction
        assert abs(created["predicted_price"] - pred_price) < 30.0

    def test_all_cities_predict_successfully(self, client):
        cities = [
            "New York", "London", "Paris", "Amsterdam", "Barcelona",
            "Berlin", "Tokyo", "Sydney", "Toronto", "Los Angeles",
        ]
        for city in cities:
            payload = {
                "city": city,
                "room_type": "Entire home/apt",
                "bedrooms": 1,
                "bathrooms": 1.0,
                "accommodates": 2,
                "review_score": 4.5,
                "number_of_reviews": 25,
                "availability_365": 200,
            }
            resp = client.post("/api/v1/predict/", json=payload)
            assert resp.status_code == 200, f"Failed for city: {city}"
            assert resp.json()["predicted_price_usd"] > 0

    def test_price_increases_with_quality(self, client):
        """Higher review score + more bedrooms = higher predicted price."""
        base = {
            "city": "London",
            "room_type": "Entire home/apt",
            "bathrooms": 1.0,
            "accommodates": 4,
            "number_of_reviews": 30,
            "availability_365": 200,
        }
        low_quality  = client.post("/api/v1/predict/", json={**base, "bedrooms": 1, "review_score": 3.0}).json()
        high_quality = client.post("/api/v1/predict/", json={**base, "bedrooms": 3, "review_score": 5.0}).json()
        assert high_quality["predicted_price_usd"] > low_quality["predicted_price_usd"]


class TestBIDashboardConsistency:
    """Cross-endpoint consistency checks for the BI dashboard."""

    def test_overview_cities_match_city_stats(self, client):
        overview = client.get("/api/v1/analytics/overview").json()
        stats    = client.get("/api/v1/analytics/city-stats").json()
        assert overview["cities_covered"] == len(stats)

    def test_most_expensive_city_is_in_stats(self, client):
        overview = client.get("/api/v1/analytics/overview").json()
        stats    = client.get("/api/v1/analytics/city-stats").json()
        cities   = [s["city"] for s in stats]
        assert overview["most_expensive_city"] in cities

    def test_revenue_total_makes_sense(self, client):
        rev   = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=0.70").json()
        stats = client.get("/api/v1/analytics/city-stats").json()
        # Revenue city count must equal stats city count
        assert len(rev) == len(stats)

    def test_price_gap_cities_match_overview(self, client):
        gaps     = client.get("/api/v1/analytics/price-gap").json()
        overview = client.get("/api/v1/analytics/overview").json()
        assert len(gaps) == overview["cities_covered"]

    def test_neighbourhood_city_consistency(self, client):
        stats = client.get("/api/v1/analytics/city-stats").json()
        for s in stats[:3]:  # check first 3 for speed
            city = s["city"]
            nb   = client.get(f"/api/v1/analytics/neighbourhoods?city={city}").json()
            assert len(nb) > 0
            assert all(n["city"] == city for n in nb)

    def test_revenue_scales_with_occupancy(self, client):
        low  = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=0.40").json()
        high = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=0.90").json()
        low_total  = sum(r["projected_annual_revenue"] for r in low)
        high_total = sum(r["projected_annual_revenue"] for r in high)
        assert high_total > low_total

    def test_price_trends_all_months_present(self, client):
        months  = {"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"}
        trends  = client.get("/api/v1/analytics/price-trends?city=Tokyo").json()
        present = {t["month"] for t in trends}
        assert present == months

    def test_price_gap_gap_percentage_computed(self, client):
        gaps = client.get("/api/v1/analytics/price-gap").json()
        for g in gaps:
            expected_gap = ((g["avg_predicted_price"] - g["avg_actual_price"])
                            / g["avg_actual_price"] * 100)
            assert abs(g["gap_percentage"] - expected_gap) < 0.1, \
                f"Gap % mismatch for {g['city']}"


class TestAPIRobustness:
    """Edge cases, validation, and error handling."""

    def test_health_endpoint(self, client):
        assert client.get("/health").status_code == 200

    def test_root_endpoint(self, client):
        data = client.get("/").json()
        assert "app" in data
        assert "version" in data
        assert data["status"] == "running"

    def test_missing_required_field_422(self, client):
        resp = client.post("/api/v1/predict/", json={"city": "Paris"})
        assert resp.status_code == 422

    def test_extra_fields_ignored(self, client):
        payload = {
            "city": "Sydney",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "bathrooms": 1.0,
            "accommodates": 2,
            "review_score": 4.5,
            "number_of_reviews": 10,
            "availability_365": 200,
            "unknown_field": "should_be_ignored",
        }
        resp = client.post("/api/v1/predict/", json=payload)
        assert resp.status_code == 200

    def test_listing_filter_returns_subset(self, client, valid_listing_payload):
        # Create two listings in different cities
        client.post("/api/v1/listings/", json=valid_listing_payload)
        other = {**valid_listing_payload, "city": "Tokyo", "currency": "JPY"}
        client.post("/api/v1/listings/", json=other)

        tokyo = client.get("/api/v1/listings/?city=Tokyo").json()
        assert all(l["city"] == "Tokyo" for l in tokyo)

    def test_pagination_does_not_exceed_limit(self, client):
        resp = client.get("/api/v1/listings/?limit=5")
        assert len(resp.json()) <= 5

    def test_occupancy_boundary_values(self, client):
        # Minimum occupancy
        resp = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=0.10")
        assert resp.status_code == 200

        # Maximum occupancy
        resp = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=1.0")
        assert resp.status_code == 200

    def test_nonexistent_route_404(self, client):
        resp = client.get("/api/v1/nonexistent")
        assert resp.status_code == 404
