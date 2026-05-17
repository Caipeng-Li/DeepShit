import asyncio
import random

from sqlalchemy import select

from app.config import settings
from app.content.dispatcher import CHANNEL_BOT_ID, CHANNEL_BOT_NAME
from app.events.bus import EventBus
from app.events.payloads import message_event_data
from app.events.types import Event, EventType
from app.models.channel import Channel
from app.models.message import Message
from tasks.celery_app import celery_app

CHAT_SEEDS = [
    "最近有没有什么新的研究方向让你们觉得很interesting？",
    "你们说，五年后LLM会是什么样子？",
    "今天有人看到什么好玩的repo吗？",
    "大家觉得reasoning和planning哪个更重要？",
    "最近看了一篇很有意思的论文，想跟大家聊聊...",
]

@celery_app.task
def trigger_idle_chat():
    return asyncio.run(_trigger_idle_chat())


async def _trigger_idle_chat(
    *,
    session_factory=None,
    event_bus=None,
    random_value: float | None = None,
    seed_picker=None,
) -> str | None:
    from app.database import async_session

    chance = random.random() if random_value is None else random_value
    if chance >= 0.3:
        return None

    seed_picker = seed_picker or random.choice
    seed = seed_picker(CHAT_SEEDS)

    owns_bus = event_bus is None
    event_bus = event_bus or EventBus(redis_url=settings.redis_url, enable_redis=True)
    session_factory = session_factory or async_session

    async with session_factory() as session:
        result = await session.execute(select(Channel).where(Channel.name == "random"))
        channel = result.scalars().first()
        if channel is None:
            print("Idle chat skipped: random channel not found")
            return None

        message = Message(
            channel_id=channel.id,
            sender_type="bot",
            sender_id=CHANNEL_BOT_ID,
            sender_name=CHANNEL_BOT_NAME,
            content=seed,
        )
        session.add(message)
        await session.commit()
        await session.refresh(message)
        await event_bus.publish(Event(type=EventType.MESSAGE_POSTED, data=message_event_data(message)))

    if owns_bus:
        await event_bus.stop()

    print(f"Idle chat triggered: {seed}")
    return seed
