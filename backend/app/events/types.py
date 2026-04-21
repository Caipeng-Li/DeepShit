from enum import Enum
from dataclasses import dataclass, field
from typing import Any
import uuid
from datetime import datetime

class EventType(str, Enum):
    CONTENT_ARRIVED = "content_arrived"
    MESSAGE_POSTED = "message_posted"
    USER_MESSAGE = "user_message"
    AGENT_CONFIG_CHANGED = "agent_config_changed"
    CHANNEL_EVENT = "channel_event"

@dataclass
class Event:
    type: EventType
    data: dict[str, Any]
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
