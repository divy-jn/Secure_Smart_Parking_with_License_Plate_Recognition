from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.security import create_access_token, normalize_plate, require_auth
from ..db import crud
from ..db.database import get_db
from ..schemas import (
    AuthRequest,
    AuthResponse,
    DetectResponse,
    EntryRequest,
    ExitRequest,
    IoTDeviceStatus,
    IoTStatusResponse,
    StatsResponse,
    UploadDetectResponse,
    VehicleLogResponse,
    VehiclesResponse,
)
from ..services.detection import detect_plate_from_image
from ..utils.image import decode_base64_image, decode_image_bytes
from iot.servo_controller import get_servo_controller

router = APIRouter()


@router.post("/auth/token", response_model=AuthResponse)
def get_token(payload: AuthRequest) -> AuthResponse:
    if (
        payload.username != settings.admin_user
        or payload.password != settings.admin_password
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(payload.username)
    return AuthResponse(access_token=token, token_type="bearer")


@router.post(
    "/detect",
    response_model=DetectResponse,
    dependencies=[Depends(require_auth)],
)
async def detect_plate(file: UploadFile = File(...)) -> DetectResponse:
    image_bytes = await file.read()
    image = decode_image_bytes(image_bytes)

    result = detect_plate_from_image(image)
    plate_number = normalize_plate(result["plate_text"])

    return DetectResponse(
        plate_number=plate_number,
        confidence=result["confidence"],
        bbox=result["bbox"],
    )


@router.post(
    "/upload-detect",
    response_model=UploadDetectResponse,
    dependencies=[Depends(require_auth)],
)
async def upload_and_detect(file: UploadFile = File(...)) -> UploadDetectResponse:
    """Upload an image for license plate detection and return detection results."""
    image_bytes = await file.read()
    image = decode_image_bytes(image_bytes)

    result = detect_plate_from_image(image)
    plate_number = normalize_plate(result["plate_text"])

    if plate_number:
        message = f"License plate detected: {plate_number}"
    else:
        message = "No license plate detected in the uploaded image."

    return UploadDetectResponse(
        plate_number=plate_number,
        confidence=result["confidence"],
        bbox=result["bbox"],
        message=message,
    )


@router.post(
    "/entry",
    response_model=VehicleLogResponse,
    dependencies=[Depends(require_auth)],
)
def log_entry(payload: EntryRequest, db: Session = Depends(get_db)) -> VehicleLogResponse:
    plate_number = payload.plate_number

    if not plate_number and payload.image_base64:
        image = decode_base64_image(payload.image_base64)
        result = detect_plate_from_image(image)
        plate_number = result["plate_text"]

    plate_number = normalize_plate(plate_number or "")
    if not plate_number:
        raise HTTPException(status_code=400, detail="plate_number missing or not detected")

    record, created = crud.log_entry(db, plate_number)

    if settings.gate_auto_open:
        get_servo_controller().open_gate()

    return VehicleLogResponse(created=created, record=crud.serialize_vehicle(record))


@router.post(
    "/exit",
    response_model=VehicleLogResponse,
    dependencies=[Depends(require_auth)],
)
def log_exit(payload: ExitRequest, db: Session = Depends(get_db)) -> VehicleLogResponse:
    plate_number = payload.plate_number

    if not plate_number and payload.image_base64:
        image = decode_base64_image(payload.image_base64)
        result = detect_plate_from_image(image)
        plate_number = result["plate_text"]

    plate_number = normalize_plate(plate_number or "")
    if not plate_number:
        raise HTTPException(status_code=400, detail="plate_number missing or not detected")

    record = crud.log_exit(db, plate_number)
    if record is None:
        raise HTTPException(status_code=404, detail="Active vehicle not found")

    return VehicleLogResponse(created=False, record=crud.serialize_vehicle(record))


@router.get(
    "/vehicles",
    response_model=VehiclesResponse,
    dependencies=[Depends(require_auth)],
)
def list_vehicles(db: Session = Depends(get_db)) -> VehiclesResponse:
    records = crud.list_active(db)
    items = [crud.serialize_vehicle(record) for record in records]
    return VehiclesResponse(count=len(items), items=items)


@router.get(
    "/logs",
    response_model=VehiclesResponse,
    dependencies=[Depends(require_auth)],
)
def list_logs(limit: int = 50, db: Session = Depends(get_db)) -> VehiclesResponse:
    records = crud.list_logs(db, limit=limit)
    items = [crud.serialize_vehicle(record) for record in records]
    return VehiclesResponse(count=len(items), items=items)


@router.get(
    "/stats",
    response_model=StatsResponse,
    dependencies=[Depends(require_auth)],
)
def get_stats(db: Session = Depends(get_db)) -> StatsResponse:
    occupied = crud.count_active(db)
    total = settings.total_parking_spots
    available = max(0, total - occupied)
    today_entries = crud.get_today_entries(db)
    today_exits = crud.get_today_exits(db)
    today_revenue = crud.get_today_revenue(db, settings.hourly_rate)
    occupancy_rate = round((occupied / total) * 100, 1) if total > 0 else 0.0

    return StatsResponse(
        total_spots=total,
        occupied=occupied,
        available=available,
        today_entries=today_entries,
        today_exits=today_exits,
        today_revenue=today_revenue,
        occupancy_rate=occupancy_rate,
    )


@router.get(
    "/iot/status",
    response_model=IoTStatusResponse,
    dependencies=[Depends(require_auth)],
)
def get_iot_status() -> IoTStatusResponse:
    """Return current IoT device statuses (simulated for demo)."""
    now = datetime.now(timezone.utc)
    servo = get_servo_controller()

    devices = [
        IoTDeviceStatus(
            device_id="CAM-01",
            device_name="Entry Camera",
            device_type="camera",
            status="online",
            last_heartbeat=now,
            connection_type="MQTT",
            details="1080p @ 30fps | License plate detection active",
        ),
        IoTDeviceStatus(
            device_id="CAM-02",
            device_name="Exit Camera",
            device_type="camera",
            status="online",
            last_heartbeat=now,
            connection_type="MQTT",
            details="1080p @ 30fps | License plate detection active",
        ),
        IoTDeviceStatus(
            device_id="GATE-01",
            device_name="Entry Gate Servo",
            device_type="gate",
            status="online" if servo.mode in ("mock", "arduino") else "offline",
            last_heartbeat=now,
            connection_type="Serial" if servo.mode == "arduino" else "Mock",
            details=f"Mode: {servo.mode} | Auto-open: {'enabled' if settings.gate_auto_open else 'disabled'}",
        ),
        IoTDeviceStatus(
            device_id="GATE-02",
            device_name="Exit Gate Servo",
            device_type="gate",
            status="online" if servo.mode in ("mock", "arduino") else "offline",
            last_heartbeat=now,
            connection_type="Serial" if servo.mode == "arduino" else "Mock",
            details=f"Mode: {servo.mode} | Auto-open: {'enabled' if settings.gate_auto_open else 'disabled'}",
        ),
        IoTDeviceStatus(
            device_id="SENS-01",
            device_name="Occupancy Sensor Array",
            device_type="sensor",
            status="online",
            last_heartbeat=now,
            connection_type="MQTT",
            details="200 bay sensors | Ultrasonic detection",
        ),
        IoTDeviceStatus(
            device_id="SENS-02",
            device_name="Environmental Monitor",
            device_type="sensor",
            status="warning",
            last_heartbeat=now,
            connection_type="HTTP",
            details="Temperature: 28°C | Humidity: 65% | Air Quality: Good",
        ),
    ]

    return IoTStatusResponse(
        devices=devices,
        gateway_status="operational",
    )
