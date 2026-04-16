import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT_DIR / "data"
LOG_DIR = ROOT_DIR / "logs"
MODEL_DIR = ROOT_DIR / "model"


def _split_list(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _to_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(value: str) -> str:
    path = Path(value)
    if path.is_absolute():
        return str(path)
    return str((ROOT_DIR / path).resolve())


@dataclass(frozen=True)
class Settings:
    api_key: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    admin_user: str
    admin_password: str
    aes_key: str
    db_path: str
    detector_mode: str
    yolo_model_path: str
    plate_class_id: Optional[int]
    min_conf: float
    ocr_provider: str
    ocr_langs: List[str]
    cors_origins: List[str]
    servo_mode: str
    arduino_port: str
    log_level: str
    gate_auto_open: bool
    total_parking_spots: int
    hourly_rate: float


settings = Settings(
    api_key=os.getenv("API_KEY", "changeme"),
    jwt_secret=os.getenv("JWT_SECRET", "changeme"),
    jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
    jwt_expire_minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "60")),
    admin_user=os.getenv("ADMIN_USER", "admin"),
    admin_password=os.getenv("ADMIN_PASSWORD", "admin123"),
    aes_key=os.getenv("AES_KEY", ""),
    db_path=_resolve_path(os.getenv("DB_PATH", str(DATA_DIR / "parking.db"))),
    detector_mode=os.getenv("DETECTOR_MODE", "yolo").lower(),
    yolo_model_path=_resolve_path(
        os.getenv("YOLO_MODEL_PATH", str(MODEL_DIR / "weights" / "license-plate.pt"))
    ),
    plate_class_id=(
        int(os.getenv("PLATE_CLASS_ID")) if os.getenv("PLATE_CLASS_ID") else None
    ),
    min_conf=float(os.getenv("MIN_CONF", "0.25")),
    ocr_provider=os.getenv("OCR_PROVIDER", "easyocr").lower(),
    ocr_langs=_split_list(os.getenv("OCR_LANGS", "en")),
    cors_origins=_split_list(os.getenv("CORS_ORIGINS", "")),
    servo_mode=os.getenv("SERVO_MODE", "mock").lower(),
    arduino_port=os.getenv("ARDUINO_PORT", ""),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    gate_auto_open=_to_bool(os.getenv("GATE_AUTO_OPEN"), True),
    total_parking_spots=int(os.getenv("TOTAL_PARKING_SPOTS", "200")),
    hourly_rate=float(os.getenv("HOURLY_RATE", "5.0")),
)
