"""
ML Predictor — loads trained XGBoost artifacts or falls back to a
rule-based estimator so the API works before training is complete.
"""
import os
import logging
import numpy as np
import pandas as pd
from pathlib import Path

logger = logging.getLogger(__name__)

# City base prices in USD (used by fallback model)
CITY_BASE_PRICES = {
    "New York":    185.0,
    "London":      160.0,
    "Paris":       140.0,
    "Amsterdam":   130.0,
    "Barcelona":   105.0,
    "Berlin":       95.0,
    "Tokyo":       110.0,
    "Sydney":      145.0,
    "Toronto":     120.0,
    "Los Angeles": 170.0,
}

ROOM_TYPE_MULTIPLIERS = {
    "Entire home/apt": 1.0,
    "Private room":    0.45,
    "Shared room":     0.25,
    "Hotel room":      0.70,
}

CITY_CURRENCY = {
    "New York": ("USD", 1.0),
    "Los Angeles": ("USD", 1.0),
    "Toronto": ("CAD", 0.74),
    "London": ("GBP", 1.27),
    "Paris": ("EUR", 1.08),
    "Amsterdam": ("EUR", 1.08),
    "Barcelona": ("EUR", 1.08),
    "Berlin": ("EUR", 1.08),
    "Tokyo": ("JPY", 0.0067),
    "Sydney": ("AUD", 0.66),
}


class MLPredictor:
    """
    Wraps XGBoost model loading and prediction.
    Falls back to a rule-based model if artifacts are not found.
    """

    def __init__(self):
        self.model = None
        self.encoders = None
        self.scaler = None
        self.feature_names = None
        self._load_artifacts()

    def _load_artifacts(self):
        try:
            import joblib
            from app.core.config import settings

            if (
                Path(settings.MODEL_PATH).exists()
                and Path(settings.ENCODER_PATH).exists()
            ):
                self.model = joblib.load(settings.MODEL_PATH)
                self.encoders = joblib.load(settings.ENCODER_PATH)
                self.scaler = joblib.load(settings.SCALER_PATH)
                self.feature_names = joblib.load(settings.FEATURE_NAMES_PATH)
                logger.info("✅ XGBoost model loaded from %s", settings.MODEL_PATH)
            else:
                logger.warning("⚠️  Model artifacts not found — using rule-based fallback")
        except Exception as exc:
            logger.error("Model load failed: %s — using fallback", exc)

    def _rule_based_predict(self, request_data: dict) -> float:
        """Simple rule-based fallback prediction (USD)."""
        city = request_data.get("city", "New York")
        room_type = request_data.get("room_type", "Entire home/apt")
        bedrooms = float(request_data.get("bedrooms", 1))
        review_score = float(request_data.get("review_score", 4.0))
        availability = int(request_data.get("availability_365", 180))

        base = CITY_BASE_PRICES.get(city, 120.0)
        multiplier = ROOM_TYPE_MULTIPLIERS.get(room_type, 1.0)

        # Bedroom scaling: +25% per extra bedroom after 1
        bedroom_factor = 1.0 + (max(bedrooms - 1, 0) * 0.25)

        # Review score bonus: up to +15% for score=5
        review_factor = 1.0 + ((review_score - 3.0) / 2.0) * 0.15

        # Scarcity factor: lower availability → slightly higher price
        scarcity = 1.0 + (1.0 - availability / 365) * 0.10

        price = base * multiplier * bedroom_factor * review_factor * scarcity

        # Add noise for realism in demo
        noise = np.random.uniform(-0.03, 0.03)
        return round(price * (1 + noise), 2)

    def predict(self, request_data: dict) -> dict:
        """
        Returns prediction dict with USD price + currency conversion.
        """
        city = request_data.get("city", "New York")
        currency, rate = CITY_CURRENCY.get(city, ("USD", 1.0))

        if self.model is not None:
            try:
                price_usd = self._xgb_predict(request_data)
            except Exception as exc:
                logger.error("XGB inference failed: %s — falling back", exc)
                price_usd = self._rule_based_predict(request_data)
        else:
            price_usd = self._rule_based_predict(request_data)

        price_local = round(price_usd / rate, 2)

        # Confidence interval: ±15%
        ci_low = round(price_usd * 0.85, 2)
        ci_high = round(price_usd * 1.15, 2)

        # Market position (simplified)
        base_market = CITY_BASE_PRICES.get(city, 120.0)
        room_mult = ROOM_TYPE_MULTIPLIERS.get(
            request_data.get("room_type", "Entire home/apt"), 1.0
        )
        market_avg = base_market * room_mult
        if price_usd < market_avg * 0.9:
            position = "below_market"
        elif price_usd > market_avg * 1.1:
            position = "above_market"
        else:
            position = "at_market"

        return {
            "predicted_price_usd": price_usd,
            "predicted_price_local": price_local,
            "currency": currency,
            "city": city,
            "room_type": request_data.get("room_type", ""),
            "confidence_interval": {"low": ci_low, "high": ci_high},
            "market_position": position,
            "similar_listings_avg": round(market_avg, 2),
        }

    def _xgb_predict(self, request_data: dict) -> float:
        """Run the trained XGBoost model."""
        df = pd.DataFrame([request_data])

        cat_cols = ["city", "room_type", "neighbourhood"]
        for col in cat_cols:
            if col in df.columns and col in self.encoders:
                le = self.encoders[col]
                df[col] = df[col].apply(
                    lambda x: le.transform([x])[0] if x in le.classes_ else -1
                )

        df = df.reindex(columns=self.feature_names, fill_value=0)
        df_scaled = self.scaler.transform(df)
        log_price = self.model.predict(df_scaled)[0]
        return float(np.expm1(log_price))


# Singleton
predictor = MLPredictor()
