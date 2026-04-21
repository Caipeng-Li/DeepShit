import pytest
import asyncio
from unittest.mock import AsyncMock
from app.events.types import Event, EventType
from app.events.bus import EventBus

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
