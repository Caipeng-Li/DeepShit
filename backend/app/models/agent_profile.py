import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, Text, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class AgentProfile(Base):
    __tablename__ = "agent_profiles"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(256))
    personality: Mapped[str] = mapped_column(Text, nullable=False)
    speaking_style: Mapped[str] = mapped_column(Text, nullable=False)
    research_interests: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    reply_tendency: Mapped[float] = mapped_column(Float, default=0.5)
    aggression: Mapped[float] = mapped_column(Float, default=0.3)
    humor: Mapped[float] = mapped_column(Float, default=0.5)
    gossip_level: Mapped[float] = mapped_column(Float, default=0.3)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    api_key: Mapped[str | None] = mapped_column(String(256))
    api_base_url: Mapped[str | None] = mapped_column(String(256))
    content_rating: Mapped[str] = mapped_column(String(16), default="mild")
    channels: Mapped[list[uuid.UUID] | None] = mapped_column(ARRAY(UUID(as_uuid=True)))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
