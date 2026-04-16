from sqlalchemy import Column, DateTime, Integer, String

from .database import Base


class VehicleLog(Base):
    __tablename__ = "vehicle_logs"

    id = Column(Integer, primary_key=True, index=True)
    plate_encrypted = Column(String, nullable=False)
    plate_hash = Column(String, index=True, nullable=False)
    entry_time = Column(DateTime(timezone=True), nullable=False)
    exit_time = Column(DateTime(timezone=True))
    status = Column(String, nullable=False)
