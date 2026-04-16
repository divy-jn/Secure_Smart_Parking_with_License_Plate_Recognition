import base64

import cv2
import numpy as np


def load_image_from_path(path: str):
    image = cv2.imread(str(path))
    if image is None:
        raise FileNotFoundError(f"Image not found: {path}")
    return image


def decode_image_bytes(image_bytes: bytes):
    data = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Invalid image bytes")
    return image


def decode_base64_image(base64_string: str):
    if "," in base64_string:
        base64_string = base64_string.split(",", 1)[1]
    image_bytes = base64.b64decode(base64_string)
    return decode_image_bytes(image_bytes)


def preprocess_plate(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh


def crop_bbox(image, bbox):
    x1, y1, x2, y2 = [int(v) for v in bbox]
    h, w = image.shape[:2]

    x1 = max(0, min(x1, w - 1))
    y1 = max(0, min(y1, h - 1))
    x2 = max(0, min(x2, w))
    y2 = max(0, min(y2, h))

    if x2 <= x1 or y2 <= y1:
        return image
    return image[y1:y2, x1:x2]


def center_crop_bbox(image, width_ratio: float = 0.7, height_ratio: float = 0.25):
    h, w = image.shape[:2]
    crop_w = int(w * width_ratio)
    crop_h = int(h * height_ratio)

    x1 = max(0, (w - crop_w) // 2)
    y1 = max(0, (h - crop_h) // 2)
    x2 = min(w, x1 + crop_w)
    y2 = min(h, y1 + crop_h)

    return [x1, y1, x2, y2]
