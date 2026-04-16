from datetime import datetime, timezone
from typing import List, Optional, Tuple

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


def serialize_vehicle(record: VehicleLog) -> dict:
    return {
        "id": record.id,
        "plate_number": decrypt_plate(record.plate_encrypted),
        "entry_time": record.entry_time,
        "exit_time": record.exit_time,
        "status": record.status,
    }
