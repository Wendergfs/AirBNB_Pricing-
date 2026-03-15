"""
Unit tests for the ML predictor (rule-based fallback).
"""
import pytest
from app.ml.predictor import MLPredictor, CITY_BASE_PRICES, CITY_CURRENCY


@pytest.fixture()
def pred():
    return MLPredictor()


class TestMLPredictor:
    def test_predict_returns_dict(self, pred):
        result = pred.predict({
            "city": "New York",
            "room_type": "Entire home/apt",
            "bedrooms": 2,
            "bathrooms": 1.0,
            "accommodates": 4,
            "review_score": 4.5,
            "availability_365": 200,
        })
        assert isinstance(result, dict)

    def test_all_required_keys_present(self, pred):
        result = pred.predict({
            "city": "Paris",
            "room_type": "Private room",
            "bedrooms": 1,
            "review_score": 4.0,
            "availability_365": 150,
        })
        for key in ["predicted_price_usd", "predicted_price_local", "currency",
                    "confidence_interval", "market_position", "similar_listings_avg"]:
            assert key in result

    def test_price_positive_all_cities(self, pred):
        for city in CITY_BASE_PRICES:
            result = pred.predict({
                "city": city,
                "room_type": "Entire home/apt",
                "bedrooms": 1,
                "review_score": 4.0,
                "availability_365": 180,
            })
            assert result["predicted_price_usd"] > 0, f"Failed for {city}"

    def test_currency_correct_per_city(self, pred):
        for city, (expected_currency, _) in CITY_CURRENCY.items():
            result = pred.predict({
                "city": city,
                "room_type": "Entire home/apt",
                "bedrooms": 1,
                "review_score": 4.0,
                "availability_365": 180,
            })
            assert result["currency"] == expected_currency

    def test_confidence_interval_structure(self, pred):
        result = pred.predict({
            "city": "Berlin",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "review_score": 4.5,
            "availability_365": 200,
        })
        ci = result["confidence_interval"]
        assert "low" in ci and "high" in ci
        assert ci["low"] < result["predicted_price_usd"] < ci["high"]

    def test_private_room_lower_than_entire(self, pred):
        base = {"city": "Sydney", "bedrooms": 1,
                "review_score": 4.5, "availability_365": 180}
        entire = pred.predict({**base, "room_type": "Entire home/apt"})
        private = pred.predict({**base, "room_type": "Private room"})
        assert entire["predicted_price_usd"] > private["predicted_price_usd"]

    def test_shared_room_cheapest(self, pred):
        base = {"city": "Amsterdam", "bedrooms": 1,
                "review_score": 4.0, "availability_365": 200}
        entire = pred.predict({**base, "room_type": "Entire home/apt"})
        shared = pred.predict({**base, "room_type": "Shared room"})
        assert entire["predicted_price_usd"] > shared["predicted_price_usd"]

    def test_high_review_score_increases_price(self, pred):
        base = {"city": "Tokyo", "room_type": "Entire home/apt",
                "bedrooms": 1, "availability_365": 180}
        low_rev = pred.predict({**base, "review_score": 3.0})
        high_rev = pred.predict({**base, "review_score": 5.0})
        assert high_rev["predicted_price_usd"] > low_rev["predicted_price_usd"]

    def test_market_position_values(self, pred):
        result = pred.predict({
            "city": "Toronto",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "review_score": 4.0,
            "availability_365": 180,
        })
        assert result["market_position"] in ("below_market", "at_market", "above_market")

    def test_new_york_more_expensive_than_berlin(self, pred):
        base = {"room_type": "Entire home/apt", "bedrooms": 1,
                "review_score": 4.5, "availability_365": 200}
        ny = pred.predict({**base, "city": "New York"})
        berlin = pred.predict({**base, "city": "Berlin"})
        assert ny["predicted_price_usd"] > berlin["predicted_price_usd"]
