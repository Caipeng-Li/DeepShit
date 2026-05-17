import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_item import ContentItem
from app.providers.base import ContentItemData


async def _new_content_items(session: AsyncSession, items: list[ContentItemData]) -> list[ContentItemData]:
    urls = [item.url for item in items if item.url]
    existing_urls = set()

    if urls:
        result = await session.execute(
            select(ContentItem.url).where(ContentItem.url.in_(urls))
        )
        existing_urls = set(result.scalars().all())

    return [item for item in items if not item.url or item.url not in existing_urls]


async def persist_new_content_items(session: AsyncSession, items: list[ContentItemData]) -> list[ContentItemData]:
    new_items = await _new_content_items(session, items)
    rows = []
    for item in new_items:
        rows.append(
            ContentItem(
                id=uuid.uuid4(),
                source=item.source,
                type=item.type,
                title=item.title,
                summary=item.summary,
                url=item.url,
                authors=item.authors or None,
                tags=item.tags or None,
                metadata_=item.metadata or None,
                fetched_at=item.fetched_at,
            )
        )

    if not rows:
        return []

    session.add_all(rows)
    await session.commit()
    return rows


async def persist_content_items(session: AsyncSession, items: list[ContentItemData]) -> int:
    return len(await persist_new_content_items(session, items))
