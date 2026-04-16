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
