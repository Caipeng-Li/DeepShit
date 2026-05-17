import asyncio

from app.config import settings
from app.events.bus import EventBus
from app.events.payloads import content_item_event_data
from app.events.types import Event, EventType
from app.providers.persistence import persist_new_content_items
from tasks.celery_app import celery_app

@celery_app.task
def fetch_daily_papers():
    asyncio.run(_fetch())

async def _fetch(provider=None, session_factory=None, event_bus=None, persist_items=None):
    from app.database import async_session
    from app.providers.arxiv_provider import ArxivProvider

    provider = provider or ArxivProvider()
    session_factory = session_factory or async_session
    persist_items = persist_items or persist_new_content_items

    owns_bus = event_bus is None
    event_bus = event_bus or EventBus(redis_url=settings.redis_url, enable_redis=True)

    items = await provider.fetch({"keywords": ["LLM", "multi-agent", "self-evolution", "deep research"], "max_results": 20})
    async with session_factory() as session:
        new_items = await persist_items(session, items)

    for item in new_items:
        await event_bus.publish(
            Event(type=EventType.CONTENT_ARRIVED, data=content_item_event_data(item))
        )

    if owns_bus:
        await event_bus.stop()

    print(f"Fetched {len(items)} papers, saved {len(new_items)}")
    return len(new_items)
