import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.events.types import Event, EventType
from app.content.dispatcher import CHANNEL_BOT_NAME, ContentDispatcher


class _FakeScalarResult:
    def __init__(self, values):
        self._values = values

    def all(self):
        return self._values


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
async def test_content_dispatcher_posts_bot_message_for_matching_channel():
    content_item_id = uuid.uuid4()
    channel_match = SimpleNamespace(
        id=uuid.uuid4(),
        name="daily-papers",
        topic_filter=["LLM"],
    )
    channel_skip = SimpleNamespace(
        id=uuid.uuid4(),
        name="vision",
        topic_filter=["vision"],
    )
    session = _FakeSession([channel_match, channel_skip])
    bus = AsyncMock()
    dispatcher = ContentDispatcher(
        event_bus=bus,
        session_factory=lambda: _FakeSessionContext(session),
    )

    event = Event(
        type=EventType.CONTENT_ARRIVED,
        data={
            "id": str(content_item_id),
            "source": "arxiv",
            "type": "paper",
            "title": "A Fresh LLM Paper",
            "summary": "new work",
            "url": "https://arxiv.org/abs/1234.5678",
            "authors": ["A. Researcher"],
            "tags": ["LLM"],
            "metadata": {"score": 0.9},
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    await dispatcher.handle_content_arrived(event)

    assert len(session.added) == 1
    message = session.added[0]
    assert message.channel_id == channel_match.id
    assert message.sender_type == "bot"
    assert message.sender_name == CHANNEL_BOT_NAME
    assert message.content_items == [content_item_id]
    assert "A Fresh LLM Paper" in message.content

    bus.publish.assert_called_once()
    published_event = bus.publish.call_args.args[0]
    assert published_event.type == EventType.MESSAGE_POSTED
    assert published_event.data["channel_id"] == str(channel_match.id)
    assert published_event.data["content_items"] == [str(content_item_id)]
