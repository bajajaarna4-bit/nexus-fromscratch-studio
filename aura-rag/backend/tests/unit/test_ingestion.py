import pytest

from services.ingestion.chunker import RecursiveSemanticChunker
from services.ingestion.deduplicator import compute_sha256
from services.ingestion.ocr_engine import OCREngine
from services.ingestion.parser import DocumentParser


def test_parse_markdown_and_chunk_with_headings() -> None:
    md = (
        "# Security Policy\n\n"
        "All API keys must be rotated every 90 days. Never commit secrets to git.\n\n"
        "## Incident Response\n\n"
        "Report any suspected breach to security@aurarag.io within 1 hour."
    )
    parser = DocumentParser()
    parsed = parser.parse_text(md, title="security.md", file_type="md")
    assert parsed.total_pages == 1
    assert "API keys" in parsed.full_text

    chunker = RecursiveSemanticChunker(chunk_size_chars=120, chunk_overlap_chars=20)
    chunks = chunker.chunk_document(parsed)
    assert len(chunks) >= 2
    assert chunks[0].chunk_index == 0
    assert chunks[0].char_start >= 0
    assert chunks[0].char_end > chunks[0].char_start
    assert any(c.section_heading == "Incident Response" for c in chunks)


def test_parse_html_strips_scripts_and_nav() -> None:
    html = (
        "<html><head><script>alert(1)</script></head>"
        "<body><nav>Menu</nav><h1>AURA Docs</h1><p>Citation grounded RAG.</p></body></html>"
    )
    parsed = DocumentParser().parse_text(html, title="index.html", file_type="html")
    assert "alert(1)" not in parsed.full_text
    assert "Menu" not in parsed.full_text
    assert "AURA Docs" in parsed.full_text
    assert "Citation grounded RAG." in parsed.full_text


def test_parse_csv_formats_rows() -> None:
    csv_text = "service,latency_ms,status\napi,42,healthy\nworker,120,healthy\n"
    parsed = DocumentParser().parse_text(csv_text, title="metrics.csv", file_type="csv")
    assert "Row 1 | service: api | latency_ms: 42 | status: healthy" in parsed.full_text
    assert "Row 2 | service: worker" in parsed.full_text


def test_dedup_hash_deterministic() -> None:
    h1 = compute_sha256("hello aura")
    h2 = compute_sha256(b"hello aura")
    assert h1 == h2
    assert len(h1) == 64


def test_ocr_density_detection() -> None:
    ocr = OCREngine()
    assert ocr.needs_ocr("   ", page_count=2) is True
    assert ocr.needs_ocr("A" * 200, page_count=2) is False


def test_chunker_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError):
        RecursiveSemanticChunker(chunk_size_chars=100, chunk_overlap_chars=100)
