import pytest
import asyncio
from unittest.mock import AsyncMock
from app.events.types import Event, EventType
from app.events.bus import DEFAULT_EVENT_CHANNEL, EventBus


class FakePubSub:
    def __init__(self):
        self.subscribed = []
        self.unsubscribed = []
        self.queue: asyncio.Queue[dict | None] = asyncio.Queue()
        self.closed = False

    async def subscribe(self, channel: str):
        self.subscribed.append(channel)

    async def unsubscribe(self, channel: str):
        self.unsubscribed.append(channel)

    async def listen(self):
        while True:
            message = await self.queue.get()
            if message is None:
                return
            yield message

    async def close(self):
        self.closed = True


class FakeRedis:
    def __init__(self):
        self.pubsub_instance = FakePubSub()
        self.published: list[tuple[str, str]] = []
        self.closed = False
        self.pinged = False

    async def ping(self):
        self.pinged = True

    def pubsub(self):
        return self.pubsub_instance

    async def publish(self, channel: str, payload: str):
        self.published.append((channel, payload))

    async def aclose(self):
        self.closed = True

@pytest.mark.asyncio
async def test_event_bus_subscribe_and_publish():
    bus = EventBus()
    handler = AsyncMock()
    bus.subscribe(EventType.MESSAGE_POSTED, handler)
    event = Event(type=EventType.MESSAGE_POSTED, data={"content": "hello"})
    await bus.publish(event)
    await asyncio.sleep(0.05)
    handler.assert_called_once()
    call_event = handler.call_args[0][0]
    assert call_event.data["content"] == "hello"

@pytest.mark.asyncio
async def test_event_bus_no_cross_talk():
    bus = EventBus()
    handler = AsyncMock()
    bus.subscribe(EventType.CONTENT_ARRIVED, handler)
    event = Event(type=EventType.MESSAGE_POSTED, data={})
    await bus.publish(event)
    await asyncio.sleep(0.05)
    handler.assert_not_called()


@pytest.mark.asyncio
async def test_event_bus_publish_uses_redis_when_enabled():
    redis_client = FakeRedis()
    bus = EventBus(enable_redis=True, redis_client=redis_client)
    event = Event(type=EventType.MESSAGE_POSTED, data={"content": "hello"})

    await bus.publish(event)

    assert len(redis_client.published) == 1
    channel, payload = redis_client.published[0]
    assert channel == DEFAULT_EVENT_CHANNEL
    round_tripped = bus._deserialize_event(payload)
    assert round_tripped.type == EventType.MESSAGE_POSTED
    assert round_tripped.data["content"] == "hello"


@pytest.mark.asyncio
async def test_event_bus_dispatches_messages_received_from_redis():
    redis_client = FakeRedis()
    bus = EventBus(enable_redis=True, redis_client=redis_client)
    handler = AsyncMock()
    bus.subscribe(EventType.CONTENT_ARRIVED, handler)

    await bus.start()
    payload = bus._serialize_event(Event(type=EventType.CONTENT_ARRIVED, data={"title": "paper"}))
    await redis_client.pubsub_instance.queue.put({"type": "message", "data": payload})
    await asyncio.sleep(0.05)
    await bus.stop()

    handler.assert_called_once()
    assert redis_client.pubsub_instance.subscribed == [DEFAULT_EVENT_CHANNEL]
    assert redis_client.pubsub_instance.unsubscribed == [DEFAULT_EVENT_CHANNEL]
