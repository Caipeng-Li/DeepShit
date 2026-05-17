import uuid
from datetime import datetime

from sqlalchemy import select

from app.agents.channel_bot import ChannelBot
from app.channels.manager import ChannelManager
from app.events.payloads import content_item_from_event_data, message_event_data
from app.events.types import Event, EventType
from app.models.channel import Channel
from app.models.message import Message


CHANNEL_BOT_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
CHANNEL_BOT_NAME = "Channel Bot"


class ContentDispatcher:
    def __init__(self, event_bus, session_factory, *, channel_bot: ChannelBot | None = None):
        self._event_bus = event_bus
        self._session_factory = session_factory
        self._channel_bot = channel_bot or ChannelBot()

    async def handle_content_arrived(self, event: Event) -> None:
        item = content_item_from_event_data(event.data)
        content_item_id = event.data.get("id")
        content_items = [uuid.UUID(content_item_id)] if content_item_id else None

        async with self._session_factory() as session:
            result = await session.execute(select(Channel))
            channels = result.scalars().all()

            channel_manager = ChannelManager()
            for channel in channels:
                channel_manager.register_channel(
                    {
                        "id": channel.id,
                        "name": channel.name,
                        "topic_filter": channel.topic_filter or [],
                    }
                )

            matched_channels = channel_manager.route_content(item.tags)

            for channel in matched_channels:
                importance = self._channel_bot.score_content(item, channel.get("topic_filter", []))
                content, _ = self._channel_bot.format_content_message(item, importance=importance)
                message = Message(
                    channel_id=channel["id"],
                    sender_type="bot",
                    sender_id=CHANNEL_BOT_ID,
                    sender_name=CHANNEL_BOT_NAME,
                    content=content,
                    content_items=content_items,
                    created_at=datetime.now(),
                )
                session.add(message)
                await session.commit()
                await session.refresh(message)
                await self._event_bus.publish(
                    Event(type=EventType.MESSAGE_POSTED, data=message_event_data(message))
                )
