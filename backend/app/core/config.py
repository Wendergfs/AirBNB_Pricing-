from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "StaySense Intelligence Platform"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = "sqlite:///./airbnb_pricing.db"
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    JWT_SECRET_KEY: str = "staysense-2026-development-secret"
    JWT_ALGORITHM: str = "HS256"
    TOKEN_EXPIRE_MINUTES: int = 60 * 24
    ADMIN_INVITE_CODE: str = "ADMIN2026"

    MODEL_PATH: str = "app/ml/artifacts/xgb_model.joblib"
    ENCODER_PATH: str = "app/ml/artifacts/label_encoders.joblib"
    SCALER_PATH: str = "app/ml/artifacts/scaler.joblib"
    FEATURE_NAMES_PATH: str = "app/ml/artifacts/feature_names.joblib"
    MODEL_VERSION: str = "pricing-engine-v2"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_TEXT_MODEL: str = "mistral:latest"
    OLLAMA_VISION_MODEL: str = "mistral:latest"
    OLLAMA_TEXT_TIMEOUT_SECONDS: float = 180.0

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
