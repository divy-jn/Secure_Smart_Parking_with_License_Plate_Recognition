from ..core.config import settings
from ..utils.image import center_crop_bbox, crop_bbox
from .ocr import OcrEngine


class PlatePipeline:
    def __init__(self) -> None:
        self.mode = settings.detector_mode.lower()
        self.model = None
        if self.mode == "yolo":
            try:
                from ultralytics import YOLO
                self.model = YOLO(settings.yolo_model_path)
            except ImportError:
                import logging
                logging.getLogger(__name__).warning(
                    "ultralytics not installed. Falling back to mock detector."
                )
                self.mode = "mock"
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning(
                    "Failed to load YOLO model: %s. Falling back to mock detector.", exc
                )
                self.mode = "mock"

        self._ocr = None
        self.plate_class_id = settings.plate_class_id

    @property
    def ocr(self):
        if self._ocr is None:
            self._ocr = OcrEngine(settings.ocr_provider, settings.ocr_langs)
        return self._ocr

    def detect_and_read(self, image) -> dict:
        bbox = None
        confidence = 0.0
        crop = None

        if self.mode == "mock":
            bbox = center_crop_bbox(image)
            crop = crop_bbox(image, bbox)
            confidence = 1.0
        else:
            if not self.model:
                raise RuntimeError("YOLO model not loaded")

            results = self.model.predict(image, verbose=False)
            boxes = results[0].boxes
            if boxes is None or len(boxes) == 0:
                return {"plate_text": "", "confidence": 0.0, "bbox": None}

            best_bbox = None
            best_conf = 0.0
            for box in boxes:
                cls_id = int(box.cls[0]) if hasattr(box.cls, "__len__") else int(box.cls)
                conf = float(box.conf[0]) if hasattr(box.conf, "__len__") else float(box.conf)

                if self.plate_class_id is not None and cls_id != self.plate_class_id:
                    continue
                if conf < settings.min_conf:
                    continue
                if conf > best_conf:
                    best_conf = conf
                    best_bbox = box.xyxy[0].tolist()

            if best_bbox is None:
                return {"plate_text": "", "confidence": 0.0, "bbox": None}

            bbox = best_bbox
            confidence = best_conf
            crop = crop_bbox(image, bbox)

        plate_text = self.ocr.read_text(crop)
        return {"plate_text": plate_text, "confidence": confidence, "bbox": bbox}


PIPELINE = PlatePipeline()


def detect_plate_from_image(image) -> dict:
    return PIPELINE.detect_and_read(image)
