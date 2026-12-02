import csv
import io
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from services.ingestion.ocr_engine import OCREngine


@dataclass
class ParsedPage:
    page_number: int
    text: str
    section_heading: str = ""


@dataclass
class ParsedDocument:
    title: str
    file_type: str
    pages: list[ParsedPage] = field(default_factory=list)
    used_ocr: bool = False

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages if p.text.strip())

    @property
    def total_pages(self) -> int:
        return max(1, len(self.pages))


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = False
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "nav", "footer", "noscript"):
            self._skip = True
        elif tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"):
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "footer", "noscript"):
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self._parts.append(data.strip() + " ")

    def get_text(self) -> str:
        raw = "".join(self._parts)
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


class DocumentParser:
    """Multi-format document parser supporting PDF, DOCX, MD, TXT, HTML, and CSV."""

    def __init__(self) -> None:
        self.ocr = OCREngine()

    def parse_bytes(self, content: bytes, filename: str, file_type: str | None = None) -> ParsedDocument:
        ext = (file_type or filename.rsplit(".", 1)[-1]).lower().strip()
        if ext == "pdf":
            return self._parse_pdf(content, filename)
        if ext == "docx":
            return self._parse_docx(content, filename)
        text = content.decode("utf-8", errors="replace")
        return self.parse_text(text, title=filename, file_type=ext)

    def parse_text(self, text: str, title: str, file_type: str = "txt") -> ParsedDocument:
        ext = file_type.lower().strip()
        if ext == "html":
            extractor = _HTMLTextExtractor()
            extractor.feed(text)
            cleaned = extractor.get_text()
            return ParsedDocument(title=title, file_type="html", pages=[ParsedPage(1, cleaned)])
        if ext == "csv":
            cleaned = self._parse_csv_text(text)
            return ParsedDocument(title=title, file_type="csv", pages=[ParsedPage(1, cleaned)])
        return ParsedDocument(title=title, file_type=ext, pages=[ParsedPage(1, text.strip())])

    def _parse_csv_text(self, text: str) -> str:
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
        if not rows:
            return ""
        headers = rows[0]
        lines = []
        for idx, row in enumerate(rows[1:], start=1):
            pairs = [f"{h}: {v}" for h, v in zip(headers, row, strict=False)]
            lines.append(f"Row {idx} | " + " | ".join(pairs))
        return "\n".join(lines)

    def _parse_pdf(self, content: bytes, title: str) -> ParsedDocument:
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=content, filetype="pdf")
            pages: list[ParsedPage] = []
            used_ocr = False
            for idx, page in enumerate(doc, start=1):
                txt = page.get_text("text").strip()
                if self.ocr.needs_ocr(txt, 1):
                    pix = page.get_pixmap()
                    ocr_res = self.ocr.extract_text_from_image_bytes(pix.tobytes("png"))
                    if ocr_res.text:
                        txt = ocr_res.text
                        used_ocr = True
                pages.append(ParsedPage(page_number=idx, text=txt))
            return ParsedDocument(title=title, file_type="pdf", pages=pages, used_ocr=used_ocr)
        except ImportError:
            # Fallback if PyMuPDF is not installed: decode printable text
            text = content.decode("utf-8", errors="ignore").strip()
            return ParsedDocument(title=title, file_type="pdf", pages=[ParsedPage(1, text)])

    def _parse_docx(self, content: bytes, title: str) -> ParsedDocument:
        try:
            import docx

            doc = docx.Document(io.BytesIO(content))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            return ParsedDocument(
                title=title,
                file_type="docx",
                pages=[ParsedPage(1, "\n\n".join(paragraphs))],
            )
        except ImportError:
            text = content.decode("utf-8", errors="ignore").strip()
            return ParsedDocument(title=title, file_type="docx", pages=[ParsedPage(1, text)])
