import asyncio
import json
from collections import defaultdict
from contextlib import suppress
from inspect import isawaitable
from typing import Awaitable, Callable

from redis.asyncio import Redis, from_url

from app.events.types import Event, EventType

Handler = Callable[[Event], Awaitable[None]]
DEFAULT_EVENT_CHANNEL = "deepshit:events"

class EventBus:
    def __init__(
        self,
        redis_url: str | None = None,
        *,
        enable_redis: bool = False,
        redis_client: Redis | None = None,
        channel_name: str = DEFAULT_EVENT_CHANNEL,
    ):
        self._handlers: dict[EventType, list[Handler]] = defaultdict(list)
        self._redis_url = redis_url
        self._enable_redis = enable_redis
        self._redis = redis_client
        self._owns_redis_client = redis_client is None
        self._channel_name = channel_name
        self._pubsub = None
        self._listener_task: asyncio.Task | None = None
        self._dispatched_ids: set[str] = set()

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        self._handlers[event_type].append(handler)

    def _serialize_event(self, event: Event) -> str:
        return json.dumps(
            {
                "type": event.type.value,
                "data": event.data,
                "event_id": event.event_id,
                "timestamp": event.timestamp,
            }
        )

    def _deserialize_event(self, payload: str) -> Event:
        raw = json.loads(payload)
        return Event(
            type=EventType(raw["type"]),
            data=raw["data"],
            event_id=raw["event_id"],
            timestamp=raw["timestamp"],
        )

    async def _dispatch(self, event: Event) -> None:
        handlers = self._handlers[event.type]
        print(f"[EventBus] Publishing {event.type}, {len(handlers)} handlers")
        for handler in handlers:
            asyncio.create_task(handler(event))

    async def _ensure_redis(self) -> Redis | None:
        if not self._enable_redis:
            return None
        if self._redis is None:
            if not self._redis_url:
                return None
            self._redis = from_url(self._redis_url, decode_responses=True)
        return self._redis

    async def _listen(self) -> None:
        assert self._pubsub is not None
        async for message in self._pubsub.listen():
            if message.get("type") != "message":
                continue
            try:
                event = self._deserialize_event(message["data"])
            except Exception as exc:
                print(f"[EventBus] Failed to decode message: {exc}")
                continue
            if event.event_id in self._dispatched_ids:
                continue
            await self._dispatch(event)

    async def start(self) -> None:
        if not self._enable_redis or self._listener_task is not None:
            return
        redis_client = await self._ensure_redis()
        if redis_client is None:
            self._enable_redis = False
            return
        try:
            await redis_client.ping()
            self._pubsub = redis_client.pubsub()
            await self._pubsub.subscribe(self._channel_name)
            self._listener_task = asyncio.create_task(self._listen())
        except Exception as exc:
            print(f"[EventBus] Redis unavailable, falling back to local dispatch: {exc}")
            self._enable_redis = False
            self._pubsub = None
            if self._owns_redis_client:
                await self._close_redis()

    async def _close_redis(self) -> None:
        if self._redis is None:
            return
        close = getattr(self._redis, "aclose", None) or getattr(self._redis, "close", None)
        if close:
            result = close()
            if isawaitable(result):
                await result
        self._redis = None

    async def stop(self) -> None:
        if self._listener_task is not None:
            self._listener_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._listener_task
            self._listener_task = None
        if self._pubsub is not None:
            await self._pubsub.unsubscribe(self._channel_name)
            close = getattr(self._pubsub, "aclose", None) or getattr(self._pubsub, "close", None)
            if close:
                result = close()
                if isawaitable(result):
                    await result
            self._pubsub = None
        if self._owns_redis_client:
            await self._close_redis()

    async def publish(self, event: Event) -> None:
        self._dispatched_ids.add(event.event_id)
        if len(self._dispatched_ids) > 500:
            self._dispatched_ids = set(list(self._dispatched_ids)[-200:])
        redis_client = await self._ensure_redis()
        if redis_client is not None and self._enable_redis:
            await redis_client.publish(self._channel_name, self._serialize_event(event))
        await self._dispatch(event)
