"""
prepare_dataset.py — Convert Indian Vehicle License Plate dataset
from Pascal VOC XML to YOLOv8 format and split into train/val.

Usage:
    python model/prepare_dataset.py --src <kaggle_dataset_path>

Output:  model/dataset/
            ├── train/images/  train/labels/
            └── val/images/    val/labels/
            dataset.yaml
"""

import argparse
import os
import random
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_voc_xml(xml_path: str) -> dict:
    """Parse a Pascal VOC XML annotation file."""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    size = root.find("size")
    if size is None:
        return None

    w = int(size.find("width").text or 0)
    h = int(size.find("height").text or 0)

    if w == 0 or h == 0:
        return None

    boxes = []
    for obj in root.findall("object"):
        bndbox = obj.find("bndbox")
        if bndbox is None:
            continue

        xmin = float(bndbox.find("xmin").text)
        ymin = float(bndbox.find("ymin").text)
        xmax = float(bndbox.find("xmax").text)
        ymax = float(bndbox.find("ymax").text)

        # Clamp to image bounds
        xmin = max(0, min(xmin, w))
        ymin = max(0, min(ymin, h))
        xmax = max(0, min(xmax, w))
        ymax = max(0, min(ymax, h))

        if xmax <= xmin or ymax <= ymin:
            continue

        # Convert to YOLO format: class x_center y_center width height (normalized)
        x_center = ((xmin + xmax) / 2) / w
        y_center = ((ymin + ymax) / 2) / h
        box_w = (xmax - xmin) / w
        box_h = (ymax - ymin) / h

        # Class 0 = license_plate (single class)
        boxes.append(f"0 {x_center:.6f} {y_center:.6f} {box_w:.6f} {box_h:.6f}")

    if not boxes:
        return None

    return {"width": w, "height": h, "labels": boxes}


def find_image_for_xml(xml_path: Path) -> Path | None:
    """Find the matching image file for an XML annotation."""
    stem = xml_path.stem
    parent = xml_path.parent
    for ext in [".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG", ".webp"]:
        img_path = parent / f"{stem}{ext}"
        if img_path.exists():
            return img_path
    return None


def main():
    parser = argparse.ArgumentParser(description="Convert VOC XML to YOLO format")
    parser.add_argument("--src", required=True, help="Path to Kaggle dataset root")
    parser.add_argument("--out", default=None, help="Output directory (default: model/dataset)")
    parser.add_argument("--val-split", type=float, default=0.15, help="Validation split ratio")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    src = Path(args.src)
    out = Path(args.out) if args.out else Path(__file__).parent / "dataset"
    val_ratio = args.val_split
    random.seed(args.seed)

    print(f"Source: {src}")
    print(f"Output: {out}")
    print(f"Val split: {val_ratio:.0%}")

    # Find all XML files recursively
    xml_files = list(src.rglob("*.xml"))
    print(f"\nFound {len(xml_files)} XML annotation files")

    # Parse and pair with images
    pairs = []  # (image_path, label_lines)
    skipped = 0

    for xml_path in xml_files:
        parsed = parse_voc_xml(str(xml_path))
        if parsed is None:
            skipped += 1
            continue

        img_path = find_image_for_xml(xml_path)
        if img_path is None:
            skipped += 1
            continue

        pairs.append((img_path, parsed["labels"]))

    print(f"Valid pairs: {len(pairs)}")
    print(f"Skipped: {skipped}")

    if not pairs:
        print("ERROR: No valid image-annotation pairs found!")
        return

    # Shuffle and split
    random.shuffle(pairs)
    val_count = max(1, int(len(pairs) * val_ratio))
    val_pairs = pairs[:val_count]
    train_pairs = pairs[val_count:]

    print(f"\nTrain: {len(train_pairs)} images")
    print(f"Val:   {len(val_pairs)} images")

    # Create output directories
    for split in ["train", "val"]:
        (out / split / "images").mkdir(parents=True, exist_ok=True)
        (out / split / "labels").mkdir(parents=True, exist_ok=True)

    # Copy files
    def copy_pair(pair, split_dir):
        img_path, labels = pair
        stem = img_path.stem
        ext = img_path.suffix

        # Handle duplicate filenames
        dest_img = out / split_dir / "images" / f"{stem}{ext}"
        counter = 1
        while dest_img.exists():
            dest_img = out / split_dir / "images" / f"{stem}_{counter}{ext}"
            counter += 1

        final_stem = dest_img.stem
        dest_lbl = out / split_dir / "labels" / f"{final_stem}.txt"

        shutil.copy2(str(img_path), str(dest_img))
        with open(dest_lbl, "w") as f:
            f.write("\n".join(labels) + "\n")

    print("\nCopying train images...")
    for p in train_pairs:
        copy_pair(p, "train")

    print("Copying val images...")
    for p in val_pairs:
        copy_pair(p, "val")

    # Create dataset.yaml
    yaml_path = out / "dataset.yaml"
    yaml_content = f"""# Indian Vehicle License Plate Dataset (YOLO format)
# Auto-generated by prepare_dataset.py

path: {out.resolve().as_posix()}
train: train/images
val: val/images

nc: 1
names:
  0: license_plate
"""
    with open(yaml_path, "w") as f:
        f.write(yaml_content)

    print(f"\n✅ Dataset prepared at: {out}")
    print(f"   dataset.yaml: {yaml_path}")
    print(f"   Train: {len(train_pairs)} images")
    print(f"   Val:   {len(val_pairs)} images")

    # Also copy a few sample images to project for demo
    samples_dir = Path(__file__).parent.parent / "samples"
    samples_dir.mkdir(exist_ok=True)
    sample_count = min(10, len(pairs))
    for i, (img_path, _) in enumerate(pairs[:sample_count]):
        dest = samples_dir / f"sample_{i+1}{img_path.suffix}"
        if not dest.exists():
            shutil.copy2(str(img_path), str(dest))
    print(f"   Samples: {sample_count} images copied to {samples_dir}")


if __name__ == "__main__":
    main()
