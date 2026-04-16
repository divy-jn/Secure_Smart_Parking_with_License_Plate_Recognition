import argparse
import sys
import time
from pathlib import Path

import cv2

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from backend.app.services.detection import PlatePipeline
from iot.servo_controller import get_servo_controller


def main() -> None:
    parser = argparse.ArgumentParser(description="Run webcam license plate detection.")
    parser.add_argument("--device", type=int, default=0, help="Webcam device index")
    parser.add_argument("--interval", type=float, default=0.8, help="Seconds between detections")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.device)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    pipeline = PlatePipeline()
    servo = get_servo_controller()
    last_run = 0.0
    last_plate = ""

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        now = time.time()
        if now - last_run >= args.interval:
            result = pipeline.detect_and_read(frame)
            if result["plate_text"]:
                last_plate = result["plate_text"]
                servo.open_gate()
            last_run = now

        overlay = f"Plate: {last_plate or '-'}"
        cv2.putText(frame, overlay, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 128, 255), 2)
        cv2.imshow("Smart Parking Webcam", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
