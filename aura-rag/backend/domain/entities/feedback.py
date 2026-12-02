from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from domain.entities.base import Base, TimestampMixin


class Feedback(Base, TimestampMixin):
    __tablename__ = "feedbacks"

    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), unique=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # +1 (thumbs up), -1 (thumbs down)
    correction_text: Mapped[str] = mapped_column(Text, default="")
    is_citation_disputed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_missing_source: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")

    # Relationships
    message = relationship("Message", back_populates="feedback")
