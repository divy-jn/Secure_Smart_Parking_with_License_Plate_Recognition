"""
train_yolo.py — Train YOLOv8 on the Indian Vehicle License Plate dataset.

Usage:
    python model/train_yolo.py --epochs 50
"""

import argparse
from pathlib import Path
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser(description="Train YOLOv8 on LPR dataset")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Starting model weights (default: yolov8n.pt)")
    args = parser.parse_args()

    # Paths
    project_dir = Path(__file__).parent.parent
    dataset_yaml = project_dir / "model" / "dataset" / "dataset.yaml"

    if not dataset_yaml.exists():
        print(f"ERROR: Dataset YAML not found at {dataset_yaml}")
        print("Please run prepare_dataset.py first.")
        return

    print(f"Training YOLOv8 on: {dataset_yaml}")
    print(f"Epochs: {args.epochs}, Batch: {args.batch}, ImgSz: {args.imgsz}")

    # Initialize model
    print(f"Loading model: {args.model}")
    model = YOLO(args.model)

    # Train
    print("\nStarting training...")
    results = model.train(
        data=str(dataset_yaml.resolve()),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project="runs",
        name="lpr_model",
        save=True,
        device="", # Auto-detect GPU/CPU
        exist_ok=True # Overwrite existing 'lpr_model' run
    )

    print("\n✅ Training complete.")
    print(f"Best model saved to: runs/lpr_model/weights/best.pt")
    
    # Copy best weights to model directory for the app to use
    best_pt = Path("runs/lpr_model/weights/best.pt")
    if best_pt.exists():
        import shutil
        dest = project_dir / "model" / "best_plate_model.pt"
        shutil.copy2(best_pt, dest)
        print(f"Copied to: {dest}")
        print(f"\nNext Steps: Update .env with:")
        print(f"DETECTOR_MODE=yolo")
        print(f"YOLO_MODEL_PATH=model/best_plate_model.pt")

if __name__ == "__main__":
    main()
