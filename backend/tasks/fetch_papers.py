import asyncio
from tasks.celery_app import celery_app

@celery_app.task
def fetch_daily_papers():
    asyncio.run(_fetch())

async def _fetch():
    from app.providers.arxiv_provider import ArxivProvider
    provider = ArxivProvider()
    items = await provider.fetch({"keywords": ["LLM", "multi-agent", "self-evolution", "deep research"], "max_results": 20})
    print(f"Fetched {len(items)} papers")
    return len(items)
