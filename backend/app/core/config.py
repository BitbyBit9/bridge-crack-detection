import os
import json
from pydantic_settings import BaseSettings
from typing import List, Dict, Any

class Settings(BaseSettings):
    PROJECT_NAME: str = "Bridge Crack Detection and Severity Assessment System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-bridge-inspection-key-2026-sp-modern")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database (Supports PostgreSQL or local SQLite)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./bridge_inspection.db")

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]

    # Storage & Validation
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", "./storage")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./storage/uploads")
    DETECTION_DIR: str = os.getenv("DETECTION_DIR", "./storage/detections")
    REPORT_DIR: str = os.getenv("REPORT_DIR", "./storage/reports")
    MAX_IMAGE_SIZE_MB: int = int(os.getenv("MAX_IMAGE_SIZE_MB", "25"))
    MAX_VIDEO_SIZE_MB: int = int(os.getenv("MAX_VIDEO_SIZE_MB", "200"))

    # Model & Inference Defaults
    DEFAULT_CONFIDENCE_THRESHOLD: float = float(os.getenv("DEFAULT_CONFIDENCE_THRESHOLD", "0.25"))
    DEFAULT_IOU_THRESHOLD: float = float(os.getenv("DEFAULT_IOU_THRESHOLD", "0.45"))
    MODEL_WEIGHTS_PATH: str = os.getenv("MODEL_WEIGHTS_PATH", "./ml/configs/yolo11s_bridge_crack.pt")
    SEG_WEIGHTS_PATH: str = os.getenv("SEG_WEIGHTS_PATH", "./ml/configs/yolo11s_seg_bridge_crack.pt")
    EVALUATION_METRICS_PATH: str = os.getenv("EVALUATION_METRICS_PATH", "./ml/evaluation/metrics.json")
    RUNTIME_CONFIG_PATH: str = os.getenv("RUNTIME_CONFIG_PATH", "./storage/runtime_config.json")

    # Live Camera Config
    LIVE_SAMPLE_INTERVAL_MS: int = int(os.getenv("LIVE_SAMPLE_INTERVAL_MS", "200"))

    # Qdrant & AI Assistant
    QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
    QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()

# Ensure storage directories exist
os.makedirs(settings.STORAGE_DIR, exist_ok=True)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.DETECTION_DIR, exist_ok=True)
os.makedirs(settings.REPORT_DIR, exist_ok=True)


def load_runtime_config() -> Dict[str, Any]:
    """Load persisted runtime inference settings."""
    defaults = {
        "default_confidence_threshold": settings.DEFAULT_CONFIDENCE_THRESHOLD,
        "default_iou_threshold": settings.DEFAULT_IOU_THRESHOLD,
        "live_sample_interval_ms": settings.LIVE_SAMPLE_INTERVAL_MS,
        "default_mm_per_pixel": None,
    }
    if os.path.exists(settings.RUNTIME_CONFIG_PATH):
        try:
            with open(settings.RUNTIME_CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
                defaults.update(saved)
        except Exception:
            pass
    return defaults


def save_runtime_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Persist runtime inference settings to disk."""
    current = load_runtime_config()
    current.update({k: v for k, v in cfg.items() if k in current})
    with open(settings.RUNTIME_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(current, f, indent=2)
    return current
