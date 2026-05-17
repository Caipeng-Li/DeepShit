from unittest.mock import AsyncMock, patch

import pytest

from app.events.types import Event, EventType
from app.main import _forward_to_websocket


@pytest.mark.asyncio
async def test_forward_to_websocket_broadcasts_user_message_events():
    event = Event(
        type=EventType.USER_MESSAGE,
        data={"channel_id": "channel-1", "content": "hello"},
    )

    with patch("app.main.broadcast_message", new=AsyncMock()) as broadcast:
        await _forward_to_websocket(event)

    broadcast.assert_called_once_with("channel-1", event.data)
