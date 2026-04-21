import uuid
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field

@dataclass
class MemoryEntry:
    content: str
    memory_type: str
    importance: float = 0.5
    emotion_tag: str | None = None
    target_agent_id: uuid.UUID | None = None
    channel_id: uuid.UUID | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None

class MemoryManager:
    def __init__(self):
        self._memories: list[MemoryEntry] = []

    def add(self, entry: MemoryEntry) -> None:
        self._memories.append(entry)

    def get_context(self, max_tokens_budget: int = 2000, channel_id: uuid.UUID | None = None) -> list[MemoryEntry]:
        now = datetime.now(timezone.utc)
        active = [m for m in self._memories if m.expires_at is None or m.expires_at > now]
        if channel_id:
            active = [m for m in active if m.channel_id is None or m.channel_id == channel_id]
        active.sort(key=lambda m: m.importance, reverse=True)
        return active[:20]

    def cleanup_expired(self) -> int:
        now = datetime.now(timezone.utc)
        before = len(self._memories)
        self._memories = [m for m in self._memories if m.expires_at is None or m.expires_at > now]
        return before - len(self._memories)
