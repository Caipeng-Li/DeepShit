import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, Text
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Channel(Base):
    __tablename__ = "channels"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    topic_filter: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    agent_roster: Mapped[list[uuid.UUID] | None] = mapped_column(ARRAY(UUID(as_uuid=True)))
    content_sources: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    moderation_level: Mapped[str] = mapped_column(String(16), default="mild")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
