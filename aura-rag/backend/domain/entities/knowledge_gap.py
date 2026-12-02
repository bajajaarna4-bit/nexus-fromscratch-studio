from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from domain.entities.base import Base, TimestampMixin


class KnowledgeGap(Base, TimestampMixin):
    __tablename__ = "knowledge_gaps"

    workspace_id: Mapped[str] = mapped_column(String(36), ForeignKey("workspaces.id"), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), default="low_confidence")  # low_confidence, user_flag, missing_source
    frequency: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(50), default="open")  # open, resolved, dismissed
    resolved_document_id: Mapped[str] = mapped_column(String(36), nullable=True)

    # Relationships
    workspace = relationship("Workspace", back_populates="knowledge_gaps")
