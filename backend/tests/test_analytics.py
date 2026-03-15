"""
Tests for /api/v1/analytics  endpoints (BI Dashboard).
"""
import pytest


class TestAnalyticsOverview:
    def test_market_overview_200(self, client):
        resp = client.get("/api/v1/analytics/overview")
        assert resp.status_code == 200

    def test_overview_has_required_fields(self, client):
        data = client.get("/api/v1/analytics/overview").json()
        required = [
            "total_listings", "cities_covered", "avg_global_price",
            "most_expensive_city", "most_affordable_city",
            "most_competitive_city", "city_stats",
        ]
        for key in required:
            assert key in data

    def test_cities_covered_count(self, client):
        data = client.get("/api/v1/analytics/overview").json()
        assert data["cities_covered"] >= 5

    def test_avg_global_price_reasonable(self, client):
        data = client.get("/api/v1/analytics/overview").json()
        # Global average should be between $50 and $500
        assert 50 < data["avg_global_price"] < 500

    def test_city_stats_list_not_empty(self, client):
        data = client.get("/api/v1/analytics/overview").json()
        assert len(data["city_stats"]) > 0

    def test_city_stats_schema(self, client):
        data = client.get("/api/v1/analytics/city-stats").json()
        assert isinstance(data, list)
        stat = data[0]
        assert "city" in stat
        assert "avg_price" in stat
        assert "listing_count" in stat
        assert stat["avg_price"] > 0
        assert stat["listing_count"] > 0


class TestPriceTrends:
    def test_trends_returns_200(self, client):
        resp = client.get("/api/v1/analytics/price-trends")
        assert resp.status_code == 200

    def test_trends_is_list(self, client):
        data = client.get("/api/v1/analytics/price-trends").json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_trends_has_12_months_per_city(self, client):
        data = client.get("/api/v1/analytics/price-trends").json()
        cities = set(item["city"] for item in data)
        for city in cities:
            city_data = [d for d in data if d["city"] == city]
            assert len(city_data) == 12, f"{city} should have 12 monthly records"

    def test_trends_city_filter(self, client):
        resp = client.get("/api/v1/analytics/price-trends?city=Paris")
        assert resp.status_code == 200
        data = resp.json()
        assert all(d["city"] == "Paris" for d in data)

    def test_trends_prices_positive(self, client):
        data = client.get("/api/v1/analytics/price-trends").json()
        assert all(d["avg_price"] > 0 for d in data)


class TestNeighbourhoods:
    def test_neighbourhood_requires_city(self, client):
        resp = client.get("/api/v1/analytics/neighbourhoods")
        assert resp.status_code == 422  # city is required

    def test_neighbourhood_returns_list(self, client):
        resp = client.get("/api/v1/analytics/neighbourhoods?city=London")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_neighbourhood_schema(self, client):
        data = client.get("/api/v1/analytics/neighbourhoods?city=Tokyo").json()
        item = data[0]
        assert "neighbourhood" in item
        assert "avg_price" in item
        assert "listing_count" in item

    def test_neighbourhood_prices_vary(self, client):
        data = client.get("/api/v1/analytics/neighbourhoods?city=New York").json()
        prices = [d["avg_price"] for d in data]
        assert max(prices) > min(prices), "Neighbourhood prices should vary"


class TestRevenueProjections:
    def test_projections_200(self, client):
        resp = client.get("/api/v1/analytics/revenue-projections")
        assert resp.status_code == 200

    def test_projections_occupancy_param(self, client):
        resp = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=0.80")
        data = resp.json()
        assert all(d["occupancy_rate"] == 0.80 for d in data)

    def test_annual_is_12x_monthly(self, client):
        data = client.get("/api/v1/analytics/revenue-projections").json()
        for item in data:
            expected = round(item["projected_monthly_revenue"] * 12, 2)
            assert abs(item["projected_annual_revenue"] - expected) < 1.0

    def test_invalid_occupancy_422(self, client):
        resp = client.get("/api/v1/analytics/revenue-projections?occupancy_rate=1.5")
        assert resp.status_code == 422


class TestPriceGap:
    def test_price_gap_200(self, client):
        resp = client.get("/api/v1/analytics/price-gap")
        assert resp.status_code == 200

    def test_price_gap_schema(self, client):
        data = client.get("/api/v1/analytics/price-gap").json()
        item = data[0]
        assert "city" in item
        assert "avg_actual_price" in item
        assert "avg_predicted_price" in item
        assert "gap_percentage" in item
        assert "overpriced_count" in item
        assert "underpriced_count" in item

    def test_counts_non_negative(self, client):
        data = client.get("/api/v1/analytics/price-gap").json()
        for item in data:
            assert item["overpriced_count"] >= 0
            assert item["underpriced_count"] >= 0
