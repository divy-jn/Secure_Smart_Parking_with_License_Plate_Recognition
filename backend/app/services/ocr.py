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
            import easyocr

            if self._reader is None:
                self._reader = easyocr.Reader(self.langs, gpu=False)
        elif self.provider == "tesseract":
            import pytesseract  # noqa: F401
        else:
            raise ValueError(f"Unsupported OCR provider: {self.provider}")

    def read_text(self, image) -> str:
        self._ensure_reader()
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
