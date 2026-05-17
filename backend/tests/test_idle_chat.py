import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.events.types import EventType
from tasks.idle_chat import _trigger_idle_chat


class _FakeScalarResult:
    def __init__(self, values):
        self._values = values

    def first(self):
        return self._values[0] if self._values else None


class _FakeExecuteResult:
    def __init__(self, values):
        self._values = values

    def scalars(self):
        return _FakeScalarResult(self._values)


class _FakeSession:
    def __init__(self, channels):
        self._channels = channels
        self.added = []

    async def execute(self, _query):
        return _FakeExecuteResult(self._channels)

    def add(self, message):
        self.added.append(message)

    async def commit(self):
        return None

    async def refresh(self, message):
        message.id = message.id or uuid.uuid4()
        message.created_at = message.created_at or datetime.now(timezone.utc)


class _FakeSessionContext:
    def __init__(self, session):
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, exc_type, exc, tb):
        return None


@pytest.mark.asyncio
async def test_idle_chat_posts_seed_to_random_channel():
    channel = SimpleNamespace(id=uuid.uuid4(), name="random")
    session = _FakeSession([channel])
    bus = AsyncMock()

    seed = await _trigger_idle_chat(
        session_factory=lambda: _FakeSessionContext(session),
        event_bus=bus,
        random_value=0.1,
        seed_picker=lambda _seeds: "hello random",
    )

    assert seed == "hello random"
    assert len(session.added) == 1
    message = session.added[0]
    assert message.channel_id == channel.id
    assert message.sender_type == "bot"
    assert message.content == "hello random"

    bus.publish.assert_called_once()
    event = bus.publish.call_args.args[0]
    assert event.type == EventType.MESSAGE_POSTED
    assert event.data["content"] == "hello random"
