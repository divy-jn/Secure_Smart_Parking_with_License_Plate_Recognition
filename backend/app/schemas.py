from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class DetectResponse(BaseModel):
    plate_number: str
    confidence: float
    bbox: Optional[List[float]]


class EntryRequest(BaseModel):
    plate_number: Optional[str] = Field(default=None, max_length=16)
    image_base64: Optional[str] = None


class ExitRequest(BaseModel):
    plate_number: Optional[str] = Field(default=None, max_length=16)
    image_base64: Optional[str] = None


class VehicleRecord(BaseModel):
    id: int
    plate_number: str
    entry_time: datetime
    exit_time: Optional[datetime]
    status: str


class VehicleLogResponse(BaseModel):
    created: bool
    record: VehicleRecord


class VehiclesResponse(BaseModel):
    count: int
    items: List[VehicleRecord]


class AuthRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str


class StatsResponse(BaseModel):
    total_spots: int
    occupied: int
    available: int
    today_entries: int
    today_exits: int
    today_revenue: float
    occupancy_rate: float


class IoTDeviceStatus(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    status: str  # "online", "offline", "warning"
    last_heartbeat: Optional[datetime]
    connection_type: str  # "MQTT", "Serial", "HTTP"
    details: Optional[str] = None


class IoTStatusResponse(BaseModel):
    devices: List[IoTDeviceStatus]
    gateway_status: str


class UploadDetectResponse(BaseModel):
    plate_number: str
    confidence: float
    bbox: Optional[List[float]]
    message: str
