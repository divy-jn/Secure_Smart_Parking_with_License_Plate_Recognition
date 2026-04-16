from typing import List

import cv2

from ..core.security import normalize_plate
from ..utils.image import preprocess_plate


class OcrEngine:
    def __init__(self, provider: str, langs: List[str]) -> None:
        self.provider = provider.lower()
        self.langs = langs
        self._reader = None

    def _ensure_reader(self) -> None:
        if self.provider == "easyocr":
            try:
                import easyocr
                if self._reader is None:
                    self._reader = easyocr.Reader(self.langs, gpu=False)
            except ImportError:
                # Fallback: return empty text if easyocr not installed
                import logging
                logging.getLogger(__name__).warning(
                    "easyocr not installed. OCR will return mock text."
                )
                self.provider = "mock"
        elif self.provider == "tesseract":
            try:
                import pytesseract  # noqa: F401
            except ImportError:
                import logging
                logging.getLogger(__name__).warning(
                    "pytesseract not installed. OCR will return mock text."
                )
                self.provider = "mock"

    def read_text(self, image) -> str:
        self._ensure_reader()

        if self.provider == "mock":
            # Return a simulated plate for demo purposes
            return normalize_plate("DEMO1234")

        processed = preprocess_plate(image)

        if self.provider == "easyocr":
            rgb = cv2.cvtColor(processed, cv2.COLOR_GRAY2RGB)
            results = self._reader.readtext(rgb)
            if not results:
                return ""
            best = max(results, key=lambda r: r[2])
            return normalize_plate(best[1])

        import pytesseract
        text = pytesseract.image_to_string(processed, config="--psm 7")
        return normalize_plate(text)
