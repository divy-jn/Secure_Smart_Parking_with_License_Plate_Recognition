from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolov8n.pt")
    print("Downloaded yolov8n.pt for testing.")


if __name__ == "__main__":
    main()
