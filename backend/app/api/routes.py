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
