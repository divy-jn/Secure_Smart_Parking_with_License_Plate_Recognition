import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from backend.app.services.detection import PlatePipeline
from backend.app.utils.image import load_image_from_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run YOLOv8 + OCR on a single image.")
    parser.add_argument("--image", required=True, help="Path to input image")
    args = parser.parse_args()

    image = load_image_from_path(args.image)
    pipeline = PlatePipeline()
    result = pipeline.detect_and_read(image)

    print("Plate text:", result["plate_text"])
    print("Confidence:", result["confidence"])
    print("BBox:", result["bbox"])


if __name__ == "__main__":
    main()
