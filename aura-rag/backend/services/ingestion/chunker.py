import re
from dataclasses import dataclass

from services.ingestion.deduplicator import compute_sha256
from services.ingestion.parser import ParsedDocument


@dataclass
class TextChunk:
    chunk_index: int
    content: str
    char_start: int
    char_end: int
    page_number: int
    section_heading: str
    content_hash: str


class RecursiveSemanticChunker:
    """Recursive semantic text splitter preserving headings, paragraphs, and offsets."""

    SEPARATORS = ["\n## ", "\n# ", "\n\n", "\n", ". ", " "]

    def __init__(self, chunk_size_chars: int = 1600, chunk_overlap_chars: int = 200) -> None:
        if chunk_overlap_chars >= chunk_size_chars:
            raise ValueError("chunk_overlap_chars must be smaller than chunk_size_chars")
        self.chunk_size = chunk_size_chars
        self.overlap = chunk_overlap_chars

    def chunk_document(self, parsed_doc: ParsedDocument) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        global_offset = 0
        chunk_idx = 0
        current_heading = ""

        for page in parsed_doc.pages:
            text = page.text.strip()
            if not text:
                continue

            raw_pieces = self._split_recursive(text, 0)
            merged_pieces = self._merge_with_overlap(raw_pieces)

            cursor = 0
            for piece in merged_pieces:
                clean_piece = piece.strip()
                if not clean_piece:
                    continue

                heading_match = re.search(r"^(#{1,4})[ \t]+(.+)$", clean_piece, re.MULTILINE)
                if heading_match:
                    current_heading = heading_match.group(2).strip()[:250]

                pos = text.find(clean_piece[:40], max(0, cursor - self.overlap))
                local_start = pos if pos != -1 else cursor
                local_end = local_start + len(clean_piece)
                cursor = local_end

                chunks.append(
                    TextChunk(
                        chunk_index=chunk_idx,
                        content=clean_piece,
                        char_start=global_offset + local_start,
                        char_end=global_offset + local_end,
                        page_number=page.page_number,
                        section_heading=current_heading,
                        content_hash=compute_sha256(clean_piece),
                    )
                )
                chunk_idx += 1

            global_offset += len(text) + 2

        return chunks

    def _split_recursive(self, text: str, sep_idx: int) -> list[str]:
        if len(text) <= self.chunk_size or sep_idx >= len(self.SEPARATORS):
            return [text]

        sep = self.SEPARATORS[sep_idx]
        parts = text.split(sep)
        if len(parts) == 1:
            return self._split_recursive(text, sep_idx + 1)

        result: list[str] = []
        for i, part in enumerate(parts):
            if sep.startswith("\n"):
                piece = (sep.lstrip("\n") + part) if i > 0 else part
            else:
                piece = (part + sep) if i < len(parts) - 1 else part
            if len(piece) > self.chunk_size:
                result.extend(self._split_recursive(piece, sep_idx + 1))
            elif piece.strip():
                result.append(piece)
        return result

    def _merge_with_overlap(self, pieces: list[str]) -> list[str]:
        if not pieces:
            return []

        merged: list[str] = []
        current = ""
        for piece in pieces:
            if not current:
                current = piece
            elif len(current) + len(piece) + 1 <= self.chunk_size:
                current = f"{current}\n{piece}".strip()
            else:
                merged.append(current)
                tail = current[-self.overlap :] if self.overlap > 0 else ""
                current = f"{tail}\n{piece}".strip() if len(tail) + len(piece) <= self.chunk_size else piece

        if current.strip():
            merged.append(current)
        return merged
