from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ERP-Self-Heal MVP"
    app_env: str = "local"

    database_url: str

    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_bucket: str = "erp-self-heal"

    ocr_engine: str = "tesseract"

    llm_provider: str = "stub"  # "stub" | "openai"
    openai_api_key: str | None = None

    confidence_threshold: float = 0.85

    cors_allow_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()  # type: ignore[call-arg]
