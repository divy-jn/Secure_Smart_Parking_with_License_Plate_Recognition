from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import VehicleLog
from ..core.security import decrypt_plate, encrypt_plate, hash_plate


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _get_active_record(db: Session, plate_hash: str) -> Optional[VehicleLog]:
    return (
        db.query(VehicleLog)
        .filter(VehicleLog.plate_hash == plate_hash, VehicleLog.status == "IN")
        .order_by(VehicleLog.entry_time.desc())
        .first()
    )


def log_entry(db: Session, plate_number: str) -> Tuple[VehicleLog, bool]:
    plate_hash = hash_plate(plate_number)
    existing = _get_active_record(db, plate_hash)
    if existing:
        return existing, False

    record = VehicleLog(
        plate_encrypted=encrypt_plate(plate_number),
        plate_hash=plate_hash,
        entry_time=_now(),
        exit_time=None,
        status="IN",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record, True


def log_exit(db: Session, plate_number: str) -> Optional[VehicleLog]:
    plate_hash = hash_plate(plate_number)
    record = _get_active_record(db, plate_hash)
    if record is None:
        return None

    record.exit_time = _now()
    record.status = "OUT"
    db.commit()
    db.refresh(record)
    return record


def list_active(db: Session) -> List[VehicleLog]:
    return (
        db.query(VehicleLog)
        .filter(VehicleLog.status == "IN")
        .order_by(VehicleLog.entry_time.desc())
        .all()
    )


def list_logs(db: Session, limit: int = 50) -> List[VehicleLog]:
    return (
        db.query(VehicleLog)
        .order_by(VehicleLog.entry_time.desc())
        .limit(limit)
        .all()
    )


def count_active(db: Session) -> int:
    return db.query(func.count(VehicleLog.id)).filter(VehicleLog.status == "IN").scalar() or 0


def get_today_entries(db: Session) -> int:
    today_start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    return (
        db.query(func.count(VehicleLog.id))
        .filter(VehicleLog.entry_time >= today_start)
        .scalar()
        or 0
    )


def get_today_exits(db: Session) -> int:
    today_start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    return (
        db.query(func.count(VehicleLog.id))
        .filter(
            VehicleLog.exit_time >= today_start,
            VehicleLog.status == "OUT",
        )
        .scalar()
        or 0
    )


def get_today_revenue(db: Session, hourly_rate: float) -> float:
    today_start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    exited_today = (
        db.query(VehicleLog)
        .filter(
            VehicleLog.exit_time >= today_start,
            VehicleLog.status == "OUT",
        )
        .all()
    )
    total = 0.0
    for record in exited_today:
        if record.entry_time and record.exit_time:
            duration = record.exit_time - record.entry_time
            hours = max(duration.total_seconds() / 3600, 1.0)
            total += hours * hourly_rate
    return round(total, 2)


def serialize_vehicle(record: VehicleLog) -> dict:
    return {
        "id": record.id,
        "plate_number": decrypt_plate(record.plate_encrypted),
        "entry_time": record.entry_time,
        "exit_time": record.exit_time,
        "status": record.status,
    }
