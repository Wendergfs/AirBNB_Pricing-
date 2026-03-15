from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "Airbnb Smart Pricing API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite:///./airbnb_pricing.db"

    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    MODEL_PATH: str = "app/ml/artifacts/xgb_model.joblib"
    ENCODER_PATH: str = "app/ml/artifacts/label_encoders.joblib"
    SCALER_PATH: str = "app/ml/artifacts/scaler.joblib"
    FEATURE_NAMES_PATH: str = "app/ml/artifacts/feature_names.joblib"

    # Optional — enables Claude-powered chatbot answers
    ANTHROPIC_API_KEY: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"   # ← ignore any unknown env vars instead of crashing


settings = Settings()
