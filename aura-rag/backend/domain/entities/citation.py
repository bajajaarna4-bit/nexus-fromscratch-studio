from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from domain.entities.base import Base, TimestampMixin


class Citation(Base, TimestampMixin):
    __tablename__ = "citations"

    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("chunks.id"), nullable=True)
    citation_index: Mapped[int] = mapped_column(Integer, nullable=False)  # 1, 2, 3...
    doc_title: Mapped[str] = mapped_column(String(255), default="")
    page_number: Mapped[int] = mapped_column(Integer, default=1)
    snippet: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="knowledge_base")  # knowledge_base, web
    source_url: Mapped[str] = mapped_column(String(1024), default="")
    char_start: Mapped[int] = mapped_column(Integer, default=0)
    char_end: Mapped[int] = mapped_column(Integer, default=0)
    relevance_score: Mapped[float] = mapped_column(Float, default=1.0)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    verification_status: Mapped[str] = mapped_column(String(50), default="entailed")  # entailed, neutral, contradicted

    # Relationships
    message = relationship("Message", back_populates="citations")
