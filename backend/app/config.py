"""
Central configuration for Intelligent Botnet Traffic Detection System.
Provides strongly-typed settings using Pydantic Settings.
"""

from pathlib import Path
import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    # Project identification
    PROJECT_NAME: str = "Intelligent Botnet Traffic Detection System"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api"

    # Base filesystem paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DATA_DIR: Path = DATA_DIR / "raw"
    CTU13_RAW_DIR: Path = RAW_DATA_DIR / "ctu13"
    PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
    REPORTS_DIR: Path = BASE_DIR / "outputs" / "reports"
    FIGURES_DIR: Path = BASE_DIR / "outputs" / "figures"
    SAVED_MODELS_DIR: Path = BASE_DIR / "saved_models"

    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/botnet_detection.db"

    # Security & Server
    SECRET_KEY: str = "botnet-detector-research-secret-key-change-in-prod"
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    MAX_UPLOAD_SIZE_MB: int = 500

    # Uncertainty thresholds (Phase 5 will refine via calibration)
    CERTAINTY_THRESHOLD_HIGH: float = 0.85
    CERTAINTY_THRESHOLD_LOW: float = 0.15

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Global settings singleton
settings = Settings()

# Ensure Matplotlib config directory is writable to avoid sandbox warnings or slow font cache scanning
if "MPLCONFIGDIR" not in os.environ:
    mpl_dir = settings.BASE_DIR / ".cache_mpl"
    mpl_dir.mkdir(parents=True, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(mpl_dir)

