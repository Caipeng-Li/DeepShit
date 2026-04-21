import asyncio
from collections import defaultdict
from typing import Callable, Awaitable
from app.events.types import Event, EventType

Handler = Callable[[Event], Awaitable[None]]

class EventBus:
    def __init__(self):
        self._handlers: dict[EventType, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        self._handlers[event_type].append(handler)

    async def publish(self, event: Event) -> None:
        for handler in self._handlers[event.type]:
            asyncio.create_task(handler(event))
