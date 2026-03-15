"""
Tunisia-specific ML predictor.
Trains on the tunisia_listings.csv dataset (10,000 rows).
Falls back to a rule-based model if the trained artifact is missing.
"""
import os
import logging
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

TUNISIA_DATA_PATH = Path(__file__).parent / "tunisia_listings.csv"
TUNISIA_MODEL_PATH = Path(__file__).parent / "tunisia_xgb_model.joblib"
TUNISIA_META_PATH  = Path(__file__).parent / "tunisia_meta.joblib"

TUNISIA_CITIES = [
    "Ariana", "Bizerte", "Djerba", "Gabes", "Hammamet",
    "Kelibia", "La Marsa", "Mahdia", "Monastir",
    "Nabeul", "Sfax", "Sousse", "Tunis",
]

TUNISIA_PROP_TYPES = ["Apartment", "Loft", "Penthouse", "Studio", "Villa"]
TUNISIA_SEASONS    = ["High", "Medium", "Low"]
TUNISIA_AMENITIES  = [
    "Air Conditioning", "Balcony", "Heating", "Kitchen",
    "Parking", "Pool", "Sea View", "Security", "Washer", "Wifi",
]

# Rule-based fallback city base prices (TND)
CITY_BASE = {
    "Ariana": 206, "Bizerte": 213, "Djerba": 223, "Gabes": 214,
    "Hammamet": 218, "Kelibia": 218, "La Marsa": 213, "Mahdia": 211,
    "Monastir": 210, "Nabeul": 211, "Sfax": 211, "Sousse": 216, "Tunis": 204,
}
PROP_MULT = {
    "Villa": 1.45, "Penthouse": 1.30, "Loft": 1.10,
    "Apartment": 1.00, "Studio": 0.72,
}
SEASON_MULT = {"High": 1.25, "Medium": 1.00, "Low": 0.78}
AMENITY_BONUS = {
    "Pool": 0.12, "Sea View": 0.10, "Balcony": 0.06,
    "Air Conditioning": 0.05, "Parking": 0.04,
    "Wifi": 0.03, "Security": 0.03, "Kitchen": 0.03,
    "Washer": 0.02, "Heating": 0.02,
}


class TunisiaPredictor:
    """
    Predicts nightly price (TND) for Tunisian Airbnb listings.
    """

    def __init__(self):
        self.model    = None
        self.meta     = None
        self._load()

    def _load(self):
        try:
            import joblib
            if TUNISIA_MODEL_PATH.exists() and TUNISIA_META_PATH.exists():
                self.model = joblib.load(TUNISIA_MODEL_PATH)
                self.meta  = joblib.load(TUNISIA_META_PATH)
                logger.info("✅ Tunisia XGBoost model loaded")
            else:
                logger.warning("⚠️  Tunisia model not found — using rule-based fallback")
        except Exception as e:
            logger.error("Tunisia model load failed: %s", e)

    def _rule_predict(self, d: dict) -> float:
        city     = d.get("city", "Tunis")
        prop     = d.get("property_type", "Apartment")
        season   = d.get("season", "Medium")
        rooms    = float(d.get("rooms", 2))
        rating   = float(d.get("rating", 4.0))
        amenities = d.get("amenities", [])

        base  = CITY_BASE.get(city, 210)
        price = base * PROP_MULT.get(prop, 1.0) * SEASON_MULT.get(season, 1.0)
        price *= 1 + max(rooms - 2, 0) * 0.12
        price *= 1 + ((rating - 3.5) / 1.5) * 0.10

        # Amenity bonuses
        for am in amenities:
            price *= 1 + AMENITY_BONUS.get(am, 0)

        return round(price, 2)

    def _xgb_predict(self, d: dict) -> float:
        amenities = d.get("amenities", [])
        row = {
            "city_enc":       self.meta["city_enc"].get(d.get("city", "Tunis"), 0),
            "prop_enc":       self.meta["prop_enc"].get(d.get("property_type", "Apartment"), 0),
            "season_enc":     self.meta["season_enc"].get(d.get("season", "Medium"), 1),
            "rooms":          float(d.get("rooms", 2)),
            "rating":         float(d.get("rating", 4.0)),
            "reviews":        float(d.get("reviews", 20)),
            "occupancy_rate": float(d.get("occupancy_rate", 0.54)),
        }
        for am in TUNISIA_AMENITIES:
            row[f"am_{am.lower().replace(' ', '_')}"] = 1 if am in amenities else 0

        X = pd.DataFrame([row])[self.meta["feature_names"]]
        log_price = self.model.predict(X)[0]
        return round(float(np.expm1(log_price)), 2)

    def predict(self, d: dict) -> dict:
        if self.model is not None:
            try:
                price = self._xgb_predict(d)
            except Exception as e:
                logger.error("XGB predict failed: %s", e)
                price = self._rule_predict(d)
        else:
            price = self._rule_predict(d)

        ci_low  = round(price * 0.85, 2)
        ci_high = round(price * 1.15, 2)

        city    = d.get("city", "Tunis")
        prop    = d.get("property_type", "Apartment")
        season  = d.get("season", "Medium")
        market  = CITY_BASE.get(city, 210) * PROP_MULT.get(prop, 1.0) * SEASON_MULT.get(season, 1.0)

        if price < market * 0.90:   pos = "below_market"
        elif price > market * 1.10: pos = "above_market"
        else:                        pos = "at_market"

        occ  = float(d.get("occupancy_rate", 0.54))
        monthly_rev = round(price * occ * 30, 2)

        return {
            "predicted_price_tnd":   price,
            "predicted_price_usd":   round(price / 3.10, 2),  # approx rate
            "currency":              "TND",
            "city":                  city,
            "property_type":         prop,
            "season":                season,
            "confidence_interval":   {"low": ci_low, "high": ci_high},
            "market_position":       pos,
            "market_avg_tnd":        round(market, 2),
            "estimated_monthly_revenue_tnd": monthly_rev,
        }

    def get_city_stats(self) -> list:
        """Return statistics per Tunisian city from dataset."""
        if not TUNISIA_DATA_PATH.exists():
            return []
        try:
            df = pd.read_csv(TUNISIA_DATA_PATH)
            stats = []
            for city in TUNISIA_CITIES:
                sub = df[df["city"] == city]
                if sub.empty:
                    continue
                stats.append({
                    "city":         city,
                    "avg_price":    round(sub["price"].mean(), 2),
                    "min_price":    round(sub["price"].min(), 2),
                    "max_price":    round(sub["price"].max(), 2),
                    "median_price": round(sub["price"].median(), 2),
                    "listing_count": len(sub),
                    "avg_rating":   round(sub["rating"].mean(), 2),
                    "avg_occupancy": round(sub["occupancy_rate"].mean(), 3),
                    "avg_monthly_revenue": round(sub["monthly_revenue"].mean(), 2),
                })
            return stats
        except Exception as e:
            logger.error("get_city_stats failed: %s", e)
            return []

    def get_season_analysis(self) -> list:
        if not TUNISIA_DATA_PATH.exists():
            return []
        try:
            df = pd.read_csv(TUNISIA_DATA_PATH)
            out = []
            for season in TUNISIA_SEASONS:
                sub = df[df["season"] == season]
                out.append({
                    "season":       season,
                    "avg_price":    round(sub["price"].mean(), 2),
                    "avg_occupancy": round(sub["occupancy_rate"].mean(), 3),
                    "avg_revenue":  round(sub["monthly_revenue"].mean(), 2),
                    "count":        len(sub),
                })
            return out
        except Exception as e:
            logger.error("get_season_analysis failed: %s", e)
            return []

    def get_amenity_impact(self) -> list:
        if not TUNISIA_DATA_PATH.exists():
            return []
        try:
            df = pd.read_csv(TUNISIA_DATA_PATH)
            base_price = df["price"].mean()
            out = []
            for am in TUNISIA_AMENITIES:
                with_am    = df[df["amenities"].str.contains(am, na=False)]["price"].mean()
                without_am = df[~df["amenities"].str.contains(am, na=False)]["price"].mean()
                count      = df["amenities"].str.contains(am, na=False).sum()
                out.append({
                    "amenity":    am,
                    "avg_price_with":    round(with_am, 2),
                    "avg_price_without": round(without_am, 2),
                    "price_premium_pct": round((with_am / without_am - 1) * 100, 1),
                    "listing_count": int(count),
                })
            return sorted(out, key=lambda x: -x["price_premium_pct"])
        except Exception as e:
            logger.error("get_amenity_impact failed: %s", e)
            return []


# Singleton
tunisia_predictor = TunisiaPredictor()
