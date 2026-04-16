import logging
import time
from typing import Optional

from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class ServoController:
    def __init__(self, mode: str, port: Optional[str]) -> None:
        self.mode = mode
        self.port = port
        self.board = None
        self.servo = None

        if self.mode == "arduino":
            try:
                import pyfirmata
            except ImportError:
                logger.warning("pyfirmata not installed. Falling back to mock servo.")
                self.mode = "mock"
                return

            if not self.port:
                logger.warning("ARDUINO_PORT not set. Falling back to mock servo.")
                self.mode = "mock"
                return

            self.board = pyfirmata.Arduino(self.port)
            self.servo = self.board.get_pin("d:9:s")

    def open_gate(self, angle: int = 90, duration: float = 2.0) -> None:
        if self.mode == "mock" or self.servo is None:
            logger.info("[SERVO] Gate opened (simulated).")
            time.sleep(duration)
            logger.info("[SERVO] Gate closed (simulated).")
            return

        self.servo.write(angle)
        time.sleep(duration)
        self.servo.write(0)

    def close(self) -> None:
        if self.board:
            self.board.exit()


_SERVO_INSTANCE: Optional[ServoController] = None


def get_servo_controller() -> ServoController:
    global _SERVO_INSTANCE
    if _SERVO_INSTANCE is None:
        _SERVO_INSTANCE = ServoController(settings.servo_mode, settings.arduino_port)
    return _SERVO_INSTANCE
