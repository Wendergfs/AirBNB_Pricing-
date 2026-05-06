from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ZoneProfile:
    name: str
    multiplier: float
    lat: float
    lon: float


@dataclass(frozen=True)
class MarketProfile:
    city: str
    country: str
    currency: str
    usd_per_local_unit: float
    avg_price_usd: float
    default_occupancy_rate: float
    volatility: float
    demand_index: float
    zones: tuple[ZoneProfile, ...]


PROPERTY_TYPE_MULTIPLIERS = {
    "Apartment": 1.0,
    "Loft": 1.12,
    "Townhouse": 1.15,
    "Condo": 1.08,
    "Villa": 1.35,
    "Boutique hotel": 1.22,
    "Studio": 0.86,
}

ROOM_TYPE_MULTIPLIERS = {
    "Entire home/apt": 1.0,
    "Private room": 0.58,
    "Shared room": 0.34,
    "Hotel room": 0.82,
}

SEASONALITY = {
    "low": 0.88,
    "shoulder": 1.0,
    "high": 1.16,
    "peak": 1.24,
}

AMENITY_WEIGHTS = {
    "Air conditioning": 0.04,
    "Balcony": 0.03,
    "Breakfast": 0.02,
    "Dedicated workspace": 0.05,
    "EV charger": 0.03,
    "Fireplace": 0.05,
    "Free parking": 0.04,
    "Gym": 0.04,
    "Hot tub": 0.09,
    "Kitchen": 0.02,
    "Pool": 0.12,
    "Sea view": 0.08,
    "Self check-in": 0.03,
    "Washer": 0.02,
    "Wifi": 0.03,
}


MARKET_PROFILES: dict[str, MarketProfile] = {
    "New York": MarketProfile(
        city="New York",
        country="United States",
        currency="USD",
        usd_per_local_unit=1.0,
        avg_price_usd=245.0,
        default_occupancy_rate=0.73,
        volatility=0.18,
        demand_index=1.14,
        zones=(
            ZoneProfile("Manhattan", 1.28, 40.7831, -73.9712),
            ZoneProfile("Brooklyn", 1.02, 40.6782, -73.9442),
            ZoneProfile("Queens", 0.88, 40.7282, -73.7949),
            ZoneProfile("SoHo", 1.22, 40.7233, -74.0030),
        ),
    ),
    "London": MarketProfile(
        city="London",
        country="United Kingdom",
        currency="GBP",
        usd_per_local_unit=1.27,
        avg_price_usd=212.0,
        default_occupancy_rate=0.71,
        volatility=0.16,
        demand_index=1.08,
        zones=(
            ZoneProfile("Westminster", 1.23, 51.4975, -0.1357),
            ZoneProfile("Camden", 1.02, 51.5390, -0.1426),
            ZoneProfile("Canary Wharf", 1.08, 51.5054, -0.0235),
            ZoneProfile("Shoreditch", 1.05, 51.5260, -0.0786),
        ),
    ),
    "Paris": MarketProfile(
        city="Paris",
        country="France",
        currency="EUR",
        usd_per_local_unit=1.08,
        avg_price_usd=196.0,
        default_occupancy_rate=0.75,
        volatility=0.14,
        demand_index=1.06,
        zones=(
            ZoneProfile("Le Marais", 1.18, 48.8575, 2.3622),
            ZoneProfile("Saint-Germain", 1.16, 48.8546, 2.3339),
            ZoneProfile("Montmartre", 0.98, 48.8867, 2.3431),
            ZoneProfile("Bastille", 1.01, 48.8530, 2.3691),
        ),
    ),
    "Barcelona": MarketProfile(
        city="Barcelona",
        country="Spain",
        currency="EUR",
        usd_per_local_unit=1.08,
        avg_price_usd=164.0,
        default_occupancy_rate=0.76,
        volatility=0.17,
        demand_index=1.05,
        zones=(
            ZoneProfile("Eixample", 1.12, 41.3917, 2.1649),
            ZoneProfile("Gothic Quarter", 1.18, 41.3839, 2.1762),
            ZoneProfile("Gracia", 0.96, 41.4036, 2.1500),
            ZoneProfile("Barceloneta", 1.10, 41.3795, 2.1896),
        ),
    ),
    "Dubai": MarketProfile(
        city="Dubai",
        country="United Arab Emirates",
        currency="AED",
        usd_per_local_unit=0.27,
        avg_price_usd=229.0,
        default_occupancy_rate=0.69,
        volatility=0.2,
        demand_index=1.12,
        zones=(
            ZoneProfile("Dubai Marina", 1.18, 25.0800, 55.1400),
            ZoneProfile("Downtown", 1.22, 25.1972, 55.2744),
            ZoneProfile("JBR", 1.15, 25.0815, 55.1372),
            ZoneProfile("Business Bay", 1.04, 25.1869, 55.2644),
        ),
    ),
    "Tunis": MarketProfile(
        city="Tunis",
        country="Tunisia",
        currency="TND",
        usd_per_local_unit=0.32,
        avg_price_usd=78.0,
        default_occupancy_rate=0.61,
        volatility=0.13,
        demand_index=0.94,
        zones=(
            ZoneProfile("Lac 2", 1.18, 36.8400, 10.2790),
            ZoneProfile("Carthage", 1.14, 36.8528, 10.3233),
            ZoneProfile("Centre Ville", 0.92, 36.8065, 10.1815),
            ZoneProfile("La Marsa", 1.16, 36.8782, 10.3247),
        ),
    ),
}

COUNTRY_CURRENCY_RATES = {
    "Australia": ("AUD", 0.66),
    "Brazil": ("BRL", 0.19),
    "Canada": ("CAD", 0.74),
    "China": ("CNY", 0.14),
    "Egypt": ("EGP", 0.021),
    "France": ("EUR", 1.08),
    "Germany": ("EUR", 1.08),
    "India": ("INR", 0.012),
    "Italy": ("EUR", 1.08),
    "Japan": ("JPY", 0.0067),
    "Mexico": ("MXN", 0.059),
    "Morocco": ("MAD", 0.1),
    "Portugal": ("EUR", 1.08),
    "Saudi Arabia": ("SAR", 0.27),
    "South Africa": ("ZAR", 0.054),
    "Spain": ("EUR", 1.08),
    "Tunisia": ("TND", 0.32),
    "Turkey": ("TRY", 0.031),
    "United Arab Emirates": ("AED", 0.27),
    "United Kingdom": ("GBP", 1.27),
    "United States": ("USD", 1.0),
}

COUNTRY_BASE_PRICE_USD = {
    "Australia": 145.0,
    "Brazil": 92.0,
    "Canada": 132.0,
    "Egypt": 64.0,
    "France": 168.0,
    "Germany": 118.0,
    "India": 58.0,
    "Italy": 142.0,
    "Japan": 126.0,
    "Mexico": 96.0,
    "Morocco": 72.0,
    "Portugal": 126.0,
    "Saudi Arabia": 118.0,
    "South Africa": 88.0,
    "Spain": 134.0,
    "Tunisia": 62.0,
    "Turkey": 82.0,
    "United Arab Emirates": 210.0,
    "United Kingdom": 178.0,
    "United States": 176.0,
}

TUNISIA_CITY_PROFILES = {
    "Tunis": (78.0, 0.61, 0.94, 36.8065, 10.1815),
    "Ariana": (64.0, 0.59, 0.9, 36.8625, 10.1956),
    "Ben Arous": (58.0, 0.57, 0.86, 36.7531, 10.2189),
    "Manouba": (52.0, 0.55, 0.82, 36.8101, 10.0956),
    "La Marsa": (91.0, 0.66, 1.03, 36.8782, 10.3247),
    "Sidi Bou Said": (105.0, 0.69, 1.08, 36.8702, 10.3417),
    "Carthage": (92.0, 0.64, 1.02, 36.8528, 10.3233),
    "Gammarth": (98.0, 0.67, 1.06, 36.9190, 10.2850),
    "La Goulette": (70.0, 0.6, 0.92, 36.8181, 10.3050),
    "Sousse": (74.0, 0.64, 0.98, 35.8256, 10.6084),
    "Hammam Sousse": (78.0, 0.64, 0.98, 35.8609, 10.6031),
    "Port El Kantaoui": (94.0, 0.68, 1.05, 35.8928, 10.5942),
    "Monastir": (68.0, 0.62, 0.94, 35.7643, 10.8113),
    "Mahdia": (67.0, 0.61, 0.93, 35.5047, 11.0622),
    "Hammamet": (86.0, 0.67, 1.04, 36.4000, 10.6167),
    "Nabeul": (66.0, 0.61, 0.93, 36.4513, 10.7350),
    "Kelibia": (73.0, 0.62, 0.96, 36.8476, 11.0939),
    "Korba": (61.0, 0.58, 0.88, 36.5786, 10.8589),
    "Bizerte": (65.0, 0.6, 0.91, 37.2744, 9.8739),
    "Tabarka": (63.0, 0.58, 0.9, 36.9544, 8.7580),
    "Djerba Midun": (88.0, 0.66, 1.04, 33.8081, 10.9923),
    "Houmt Souk": (82.0, 0.65, 1.0, 33.8758, 10.8575),
    "Ajim": (61.0, 0.57, 0.86, 33.7247, 10.7511),
    "Zarzis": (66.0, 0.6, 0.92, 33.5039, 11.1122),
    "Medenine": (50.0, 0.53, 0.78, 33.3549, 10.5055),
    "Tataouine": (47.0, 0.52, 0.76, 32.9297, 10.4518),
    "Sfax": (56.0, 0.56, 0.84, 34.7406, 10.7603),
    "Kairouan": (49.0, 0.53, 0.8, 35.6781, 10.0963),
    "Gabes": (52.0, 0.54, 0.82, 33.8815, 10.0982),
    "Gafsa": (48.0, 0.52, 0.78, 34.4250, 8.7842),
    "Tozeur": (63.0, 0.58, 0.91, 33.9197, 8.1335),
    "Douz": (58.0, 0.56, 0.88, 33.4663, 9.0203),
    "Kebili": (50.0, 0.52, 0.78, 33.7044, 8.9690),
    "Beja": (47.0, 0.52, 0.76, 36.7256, 9.1817),
    "Jendouba": (46.0, 0.51, 0.75, 36.5011, 8.7802),
    "Le Kef": (45.0, 0.5, 0.74, 36.1742, 8.7049),
    "Siliana": (43.0, 0.5, 0.72, 36.0833, 9.3667),
    "Zaghouan": (49.0, 0.53, 0.8, 36.4029, 10.1429),
    "Kasserine": (44.0, 0.5, 0.72, 35.1676, 8.8365),
}


def _tunisia_zones(city: str, lat: float, lon: float) -> tuple[ZoneProfile, ...]:
    coastal = city in {
        "La Marsa",
        "Sidi Bou Said",
        "Carthage",
        "Gammarth",
        "La Goulette",
        "Sousse",
        "Hammam Sousse",
        "Port El Kantaoui",
        "Monastir",
        "Mahdia",
        "Hammamet",
        "Nabeul",
        "Kelibia",
        "Korba",
        "Bizerte",
        "Tabarka",
        "Djerba Midun",
        "Houmt Souk",
        "Ajim",
        "Zarzis",
    }
    premium_zone = "Waterfront" if coastal else "Central"
    return (
        ZoneProfile(premium_zone, 1.14 if coastal else 1.08, lat, lon),
        ZoneProfile("City Center", 1.0, lat + 0.01, lon + 0.01),
        ZoneProfile("Residential", 0.88, lat - 0.012, lon - 0.01),
        ZoneProfile("Suburban", 0.8, lat + 0.018, lon - 0.014),
    )


for _city, (_avg, _occupancy, _demand, _lat, _lon) in TUNISIA_CITY_PROFILES.items():
    MARKET_PROFILES.setdefault(
        _city,
        MarketProfile(
            city=_city,
            country="Tunisia",
            currency="TND",
            usd_per_local_unit=0.32,
            avg_price_usd=_avg,
            default_occupancy_rate=_occupancy,
            volatility=0.13,
            demand_index=_demand,
            zones=_tunisia_zones(_city, _lat, _lon),
        ),
    )


class MLPredictor:
    def __init__(self) -> None:
        self.model = None
        self.encoders = None
        self.scaler = None
        self.feature_names = None
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        try:
            import joblib

            if Path(settings.MODEL_PATH).exists() and Path(settings.ENCODER_PATH).exists():
                self.model = joblib.load(settings.MODEL_PATH)
                self.encoders = joblib.load(settings.ENCODER_PATH)
                self.scaler = joblib.load(settings.SCALER_PATH)
                self.feature_names = joblib.load(settings.FEATURE_NAMES_PATH)
                logger.info("Loaded pricing model artifacts from %s", settings.MODEL_PATH)
            else:
                logger.info("Pricing artifacts not found, running heuristic engine only")
        except Exception as exc:
            logger.warning("Pricing artifact load failed: %s", exc)

    def get_market(self, city: str, country: str | None = None) -> MarketProfile:
        normalized_city = (city or "New York").strip()
        normalized_country = (country or "").strip()
        market = MARKET_PROFILES.get(normalized_city)
        if market is None:
            market = next(
                (item for name, item in MARKET_PROFILES.items() if name.lower() == normalized_city.lower()),
                None,
            )
        if market is None:
            if not normalized_country:
                for catalog_market in MARKET_PROFILES.values():
                    if catalog_market.city.lower() == normalized_city.lower():
                        normalized_country = catalog_market.country
                        break
            fallback = MARKET_PROFILES["New York"]
            country_anchor = next(
                (item for item in MARKET_PROFILES.values() if normalized_country and item.country.lower() == normalized_country.lower()),
                fallback,
            )
            currency, rate = COUNTRY_CURRENCY_RATES.get(normalized_country, (country_anchor.currency, country_anchor.usd_per_local_unit))
            avg_price = COUNTRY_BASE_PRICE_USD.get(normalized_country, country_anchor.avg_price_usd * 0.82)
            anchor_zone = country_anchor.zones[0]
            return MarketProfile(
                city=normalized_city,
                country=normalized_country or country_anchor.country,
                currency=currency,
                usd_per_local_unit=rate,
                avg_price_usd=avg_price,
                default_occupancy_rate=0.6 if normalized_country == "Tunisia" else 0.64,
                volatility=0.18,
                demand_index=0.9 if normalized_country == "Tunisia" else 0.96,
                zones=(
                    ZoneProfile("Central", 1.06, anchor_zone.lat, anchor_zone.lon),
                    ZoneProfile("Near downtown", 1.0, anchor_zone.lat + 0.012, anchor_zone.lon + 0.012),
                    ZoneProfile("Residential", 0.9, anchor_zone.lat - 0.014, anchor_zone.lon - 0.011),
                    ZoneProfile("Suburban", 0.82, anchor_zone.lat + 0.018, anchor_zone.lon - 0.016),
                ),
            )
        return market

    def _zone_multiplier(self, market: MarketProfile, zone: str | None) -> tuple[float, str]:
        if not zone:
            return 1.0, market.zones[0].name
        for item in market.zones:
            if item.name.lower() == zone.lower():
                return item.multiplier, item.name
        return 1.0, zone

    def _heuristic_prediction(self, request_data: dict) -> tuple[float, dict]:
        market = self.get_market(request_data["city"], request_data.get("country"))
        zone_multiplier, normalized_zone = self._zone_multiplier(
            market,
            request_data.get("zone") or request_data.get("neighbourhood"),
        )
        property_multiplier = PROPERTY_TYPE_MULTIPLIERS.get(request_data.get("property_type", "Apartment"), 1.0)
        room_multiplier = ROOM_TYPE_MULTIPLIERS.get(request_data.get("room_type", "Entire home/apt"), 1.0)
        season_multiplier = SEASONALITY.get(request_data.get("season", "shoulder"), 1.0)

        guests = request_data.get("guests", request_data.get("accommodates", 2))
        bedrooms = float(request_data.get("bedrooms", 1))
        bathrooms = float(request_data.get("bathrooms", 1))
        beds = int(request_data.get("beds", max(1, math.ceil(bedrooms))))
        review_score = float(request_data.get("review_score", 4.6))
        review_count = int(request_data.get("review_count", request_data.get("number_of_reviews", 20)))
        availability_365 = int(request_data.get("availability_365", 220))
        amenities = request_data.get("amenities", [])

        capacity_factor = 1.0 + max(guests - 2, 0) * 0.075
        bedroom_factor = 1.0 + max(bedrooms - 1.0, 0) * 0.11
        bathroom_factor = 1.0 + max(bathrooms - 1.0, 0) * 0.05
        bed_factor = 1.0 + max(beds - 1, 0) * 0.03
        review_factor = 0.94 + (review_score / 5.0) * 0.14
        review_volume_factor = 0.96 + min(math.log1p(review_count) / math.log1p(180), 1.0) * 0.08
        availability_factor = 1.0 + (1 - availability_365 / 365) * 0.09
        amenity_factor = 1.0 + sum(AMENITY_WEIGHTS.get(item, 0.015) for item in amenities)
        host_factor = 1.05 if request_data.get("superhost") or request_data.get("is_superhost") else 1.0
        instant_factor = 1.02 if request_data.get("instant_book") else 1.0

        predicted_price = (
            market.avg_price_usd
            * property_multiplier
            * room_multiplier
            * zone_multiplier
            * season_multiplier
            * market.demand_index
            * capacity_factor
            * bedroom_factor
            * bathroom_factor
            * bed_factor
            * review_factor
            * review_volume_factor
            * availability_factor
            * amenity_factor
            * host_factor
            * instant_factor
        )
        predicted_price = round(max(predicted_price, market.avg_price_usd * 0.35), 2)
        return predicted_price, {
            "market": market,
            "zone": normalized_zone,
            "zone_multiplier": zone_multiplier,
            "property_multiplier": property_multiplier,
            "room_multiplier": room_multiplier,
            "season_multiplier": season_multiplier,
            "capacity_factor": capacity_factor,
            "bedroom_factor": bedroom_factor,
            "bathroom_factor": bathroom_factor,
            "bed_factor": bed_factor,
            "review_factor": review_factor,
            "review_volume_factor": review_volume_factor,
            "availability_factor": availability_factor,
            "amenity_factor": amenity_factor,
            "host_factor": host_factor,
            "instant_factor": instant_factor,
        }

    def _xgb_predict(self, request_data: dict) -> float:
        if self.model is None:
            raise RuntimeError("Model artifacts unavailable")
        df = pd.DataFrame(
            [
                {
                    "city": request_data["city"],
                    "room_type": request_data["room_type"],
                    "bedrooms": request_data["bedrooms"],
                    "bathrooms": request_data["bathrooms"],
                    "accommodates": request_data["guests"],
                    "review_score": request_data["review_score"],
                    "number_of_reviews": request_data["review_count"],
                    "availability_365": request_data["availability_365"],
                    "neighbourhood": request_data.get("zone") or request_data.get("neighbourhood"),
                    "latitude": request_data.get("latitude"),
                    "longitude": request_data.get("longitude"),
                }
            ]
        )
        for column in ["city", "room_type", "neighbourhood"]:
            if column in df.columns and self.encoders and column in self.encoders:
                encoder = self.encoders[column]
                df[column] = df[column].apply(lambda value: encoder.transform([value])[0] if value in encoder.classes_ else -1)

        df = df.reindex(columns=self.feature_names, fill_value=0)
        df_scaled = self.scaler.transform(df)
        log_price = self.model.predict(df_scaled)[0]
        return float(np.expm1(log_price))

    def _market_percentile(self, predicted_price: float, market_average: float) -> float:
        ratio = predicted_price / max(market_average, 1)
        if ratio <= 0.82:
            return 18.0
        if ratio <= 0.94:
            return 34.0
        if ratio <= 1.06:
            return 55.0
        if ratio <= 1.18:
            return 72.0
        return 88.0

    def _explain(self, price_usd: float, trace: dict, amenities: list[str]) -> dict:
        market = trace["market"]
        components = [
            ("Market demand", market.avg_price_usd * (market.demand_index - 1), "Local demand and booking velocity support a premium."),
            ("Zone quality", market.avg_price_usd * (trace["zone_multiplier"] - 1), f"{trace['zone']} is priced above the city average."),
            ("Property type", market.avg_price_usd * (trace["property_multiplier"] - 1), "Larger or more premium property formats lift willingness to pay."),
            ("Room type", market.avg_price_usd * (trace["room_multiplier"] - 1), "Entire homes and hotel-like units command higher ADR."),
            ("Seasonality", market.avg_price_usd * (trace["season_multiplier"] - 1), "Seasonal demand changes the pricing ceiling."),
            ("Guest capacity", price_usd * (trace["capacity_factor"] - 1) * 0.22, "Higher guest capacity broadens the reachable traveler segment."),
            ("Bedrooms", price_usd * (trace["bedroom_factor"] - 1) * 0.19, "More bedrooms improve family and group appeal."),
            ("Bathrooms", price_usd * (trace["bathroom_factor"] - 1) * 0.1, "Extra bathrooms support larger booking groups."),
            ("Reviews", price_usd * (trace["review_factor"] - 1) * 0.4, "Quality perception from review score influences conversion."),
            ("Review volume", price_usd * (trace["review_volume_factor"] - 1) * 0.3, "More reviews reduce booking uncertainty."),
            ("Availability", price_usd * (trace["availability_factor"] - 1) * 0.25, "Scarcer calendars can tolerate higher pricing."),
            ("Amenities", price_usd * (trace["amenity_factor"] - 1) * 0.55, "Premium amenities add measurable willingness to pay."),
            ("Superhost", price_usd * (trace["host_factor"] - 1) * 0.2, "Superhost trust increases pricing power."),
            ("Instant book", price_usd * (trace["instant_factor"] - 1) * 0.15, "Lower friction improves conversion at slightly higher rates."),
        ]

        ranked = sorted(components, key=lambda item: item[1], reverse=True)
        positives = [
            {
                "feature": name,
                "impact": round(value, 2),
                "direction": "positive",
                "narrative": text,
            }
            for name, value, text in ranked
            if value > 0
        ][:4]
        negatives = [
            {
                "feature": name,
                "impact": round(value, 2),
                "direction": "negative",
                "narrative": text,
            }
            for name, value, text in ranked[::-1]
            if value < 0
        ][:4]

        method = "heuristic_shap_proxy"
        try:
            import shap  # noqa: F401

            if self.model is not None:
                method = "tree_shap_ready"
        except Exception:
            pass

        if not negatives:
            missing = [name for name in ["Pool", "Dedicated workspace", "Free parking", "Sea view"] if name not in amenities]
            negatives = [
                {
                    "feature": item,
                    "impact": round(-price_usd * 0.04, 2),
                    "direction": "negative",
                    "narrative": f"Adding {item.lower()} would likely improve rate potential.",
                }
                for item in missing[:3]
            ]

        return {
            "method": method,
            "summary": f"Pricing is driven most strongly by {positives[0]['feature'].lower() if positives else 'market demand'} and zone quality.",
            "top_positive": positives,
            "top_negative": negatives,
        }

    def _recommendations(self, request_data: dict, market_position: str, competitiveness_score: float) -> list[dict]:
        amenities = set(request_data.get("amenities", []))
        recommendations = []
        if "Dedicated workspace" not in amenities:
            recommendations.append(
                {
                    "title": "Add a work-friendly amenity set",
                    "impact": "Medium",
                    "action": "Add a desk, ergonomic chair, and stronger listing photos to lift weekday demand.",
                }
            )
        if "Pool" not in amenities and request_data["city"] in {"Dubai", "Tunis", "Barcelona"}:
            recommendations.append(
                {
                    "title": "Create a premium differentiation angle",
                    "impact": "High",
                    "action": "Prioritize outdoor or lifestyle amenities such as pool access or terrace marketing to justify higher ADR.",
                }
            )
        if market_position == "above_market":
            recommendations.append(
                {
                    "title": "Reduce entry pricing to improve conversion",
                    "impact": "High",
                    "action": "Start 6-8% below your current price band on low-demand days, then re-expand during peak windows.",
                }
            )
        if competitiveness_score < 70:
            recommendations.append(
                {
                    "title": "Improve competitiveness score",
                    "impact": "Medium",
                    "action": "Bundle instant book, flexible cancellation, and a review-generation plan to improve ranking and conversion.",
                }
            )
        recommendations.append(
            {
                "title": "Use demand-based pricing windows",
                "impact": "High",
                "action": "Apply the recommended weekend and peak-season pricing bands rather than a flat nightly rate.",
            }
        )
        return recommendations[:4]

    def _forecast(self, price_usd: float, market: MarketProfile) -> list[dict]:
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        current_month = datetime.utcnow().month - 1
        factors = [0.92, 0.95, 1.0, 1.02, 1.06, 1.12, 1.18, 1.2, 1.08, 1.01, 0.97, 0.93]
        forecast = []
        for offset in range(6):
            index = (current_month + offset) % 12
            factor = factors[index] * (0.97 + market.demand_index * 0.03)
            forecast.append(
                {
                    "period": month_names[index],
                    "expected_price": round(price_usd * factor, 2),
                    "demand_index": round(min(max(market.demand_index * factors[index], 0.7), 1.35), 2),
                }
            )
        return forecast

    def predict(self, request_data: dict) -> dict:
        price_usd, trace = self._heuristic_prediction(request_data)
        if self.model is not None:
            try:
                model_price = self._xgb_predict(request_data)
                price_usd = round(price_usd * 0.68 + model_price * 0.32, 2)
            except Exception as exc:
                logger.warning("Model inference failed, continuing with heuristic engine: %s", exc)

        market = trace["market"]
        market_average = round(
            market.avg_price_usd * trace["property_multiplier"] * trace["room_multiplier"] * trace["zone_multiplier"],
            2,
        )
        percentile = self._market_percentile(price_usd, market_average)
        if price_usd < market_average * 0.93:
            market_position = "below_market"
        elif price_usd > market_average * 1.08:
            market_position = "above_market"
        else:
            market_position = "at_market"

        uncertainty = 0.08 + market.volatility * 0.22
        if request_data.get("review_count", request_data.get("number_of_reviews", 20)) < 10:
            uncertainty += 0.03
        confidence_low = round(price_usd * (1 - uncertainty), 2)
        confidence_high = round(price_usd * (1 + uncertainty), 2)

        price_pressure = (price_usd - market_average) / max(market_average, 1)
        occupancy_rate = request_data.get("base_occupancy_rate", market.default_occupancy_rate)
        occupancy_rate = occupancy_rate - price_pressure * 0.18 + (trace["amenity_factor"] - 1) * 0.25 + (trace["review_factor"] - 1) * 0.18
        occupancy_rate = round(min(max(occupancy_rate, 0.35), 0.92), 2)

        monthly_revenue = round(price_usd * occupancy_rate * 30, 2)
        annual_revenue = round(monthly_revenue * 12, 2)
        competitiveness_score = 84 - abs(price_pressure) * 55 + (trace["review_factor"] - 1) * 70 + (trace["amenity_factor"] - 1) * 38
        competitiveness_score = round(min(max(competitiveness_score, 42), 98), 1)

        predicted_price_local = round(price_usd / market.usd_per_local_unit, 2)
        dynamic_pricing = {
            "recommended_price": price_usd,
            "min_price": round(price_usd * 0.9, 2),
            "max_price": round(price_usd * 1.12, 2),
            "weekend_price": round(price_usd * 1.08, 2),
            "peak_season_price": round(price_usd * 1.18, 2),
            "off_season_price": round(price_usd * 0.88, 2),
            "strategy_note": "Keep weekday entry pricing tighter, then expand on weekends and high-demand event windows.",
        }

        explainability = self._explain(price_usd, trace, request_data.get("amenities", []))
        recommendations = self._recommendations(request_data, market_position, competitiveness_score)

        return {
            "predicted_price_usd": price_usd,
            "predicted_price_local": predicted_price_local,
            "currency": market.currency,
            "city": market.city,
            "room_type": request_data.get("room_type", "Entire home/apt"),
            "property_type": request_data.get("property_type", "Apartment"),
            "confidence_interval": {
                "low": confidence_low,
                "high": confidence_high,
            },
            "market_position": market_position,
            "similar_listings_avg": market_average,
            "market_comparison": {
                "average_price": market_average,
                "percentile_25": round(market_average * 0.84, 2),
                "percentile_75": round(market_average * 1.18, 2),
                "percentile_90": round(market_average * 1.36, 2),
                "market_percentile": percentile,
                "market_position": market_position,
                "similar_listings_avg": market_average,
            },
            "competitiveness_score": competitiveness_score,
            "revenue_estimate": {
                "occupancy_rate": occupancy_rate,
                "nightly_price": price_usd,
                "projected_monthly_revenue": monthly_revenue,
                "projected_annual_revenue": annual_revenue,
                "revpar": round(price_usd * occupancy_rate, 2),
            },
            "dynamic_pricing": dynamic_pricing,
            "explanation": explainability,
            "recommendations": recommendations,
            "forecast": self._forecast(price_usd, market),
            "occupancy_rate": occupancy_rate,
            "model_version": settings.MODEL_VERSION,
        }

    def simulate(self, request_data: dict, scenarios: list[dict]) -> dict:
        baseline = self.predict(request_data)
        results = []
        for scenario in scenarios:
            merged = {**request_data, **scenario.get("overrides", {})}
            if "amenities" in request_data or "amenities" in scenario.get("overrides", {}):
                merged["amenities"] = scenario.get("overrides", {}).get("amenities", request_data.get("amenities", []))
            scenario_result = self.predict(merged)
            results.append(
                {
                    "name": scenario["name"],
                    "price_delta": round(scenario_result["predicted_price_usd"] - baseline["predicted_price_usd"], 2),
                    "revenue_delta": round(
                        scenario_result["revenue_estimate"]["projected_monthly_revenue"]
                        - baseline["revenue_estimate"]["projected_monthly_revenue"],
                        2,
                    ),
                    "result": scenario_result,
                }
            )
        return {"baseline": baseline, "scenarios": results}

    def reference_data(self) -> dict:
        return {
            "markets": [
                {
                    "city": market.city,
                    "country": market.country,
                    "currency": market.currency,
                    "average_price": market.avg_price_usd,
                    "default_occupancy_rate": market.default_occupancy_rate,
                    "zones": [{"label": zone.name, "value": zone.name} for zone in market.zones],
                }
                for market in MARKET_PROFILES.values()
            ],
            "property_types": [{"label": name, "value": name} for name in PROPERTY_TYPE_MULTIPLIERS],
            "room_types": [{"label": name, "value": name} for name in ROOM_TYPE_MULTIPLIERS],
            "amenities": [{"label": name, "value": name} for name in sorted(AMENITY_WEIGHTS)],
        }


predictor = MLPredictor()
