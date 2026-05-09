"""
OCR Engine for extracting text from images and scanned documents.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

try:
    import pytesseract
    from PIL import Image, UnidentifiedImageError
    _HAS_PYTESSERACT = True
except ImportError:
    _HAS_PYTESSERACT = False

try:
    import easyocr
    _HAS_EASYOCR = True
except ImportError:
    _HAS_EASYOCR = False


class OCREngine:
    """Extracts text from images using OCR."""

    def __init__(self) -> None:
        self._easyocr_reader: Any | None = None
        self._tesseract_available: bool = False

        if _HAS_PYTESSERACT:
            try:
                # Check if tesseract binary is available in PATH
                pytesseract.get_tesseract_version()
                self._tesseract_available = True
                log.debug("Tesseract OCR is available.")
            except Exception as e:
                log.debug("Tesseract binary not found in PATH: %s", e)

    def extract_text(self, file_path: Path) -> str:
        """Extract text from an image file using available OCR tools.

        Args:
            file_path: Absolute path to the image file.

        Returns:
            Extracted text as a string, or empty string if extraction fails.
        """
        if not file_path.exists() or not file_path.is_file():
            return ""

        # Try Tesseract first
        if self._tesseract_available:
            try:
                with Image.open(file_path) as img:
                    text = pytesseract.image_to_string(img)
                    return text.strip()
            except Exception as e:
                log.debug("Tesseract OCR failed for %s: %s", file_path, e)

        # Fallback to EasyOCR if available
        if _HAS_EASYOCR:
            try:
                if self._easyocr_reader is None:
                    # Initialize lazily as it takes a while to load PyTorch models
                    self._easyocr_reader = easyocr.Reader(['en'], gpu=False, verbose=False)

                results = self._easyocr_reader.readtext(str(file_path), detail=0)
                return " ".join(results).strip()
            except Exception as e:
                log.debug("EasyOCR failed for %s: %s", file_path, e)

        return ""
