from dataclasses import dataclass


@dataclass
class OCRResult:
    text: str
    confidence: float
    used_ocr: bool = False


class OCREngine:
    """OCR fallback engine for scanned PDFs with low extracted character density."""

    MIN_CHARS_PER_PAGE = 50

    def needs_ocr(self, extracted_text: str, page_count: int) -> bool:
        if page_count <= 0:
            return False
        avg_chars = len(extracted_text.strip()) / page_count
        return avg_chars < self.MIN_CHARS_PER_PAGE

    def extract_text_from_image_bytes(self, image_bytes: bytes) -> OCRResult:
        """Attempt OCR via pytesseract if installed, else return graceful empty marker."""
        try:
            import io

            import pytesseract
            from PIL import Image

            img = Image.open(io.BytesIO(image_bytes))
            text = pytesseract.image_to_string(img)
            return OCRResult(text=text.strip(), confidence=0.85 if text.strip() else 0.0, used_ocr=True)
        except Exception:
            return OCRResult(text="", confidence=0.0, used_ocr=False)
