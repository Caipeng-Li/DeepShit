import uuid

class ChannelManager:
    def __init__(self):
        self._channels: dict[uuid.UUID, dict] = {}

    def register_channel(self, channel: dict) -> None:
        self._channels[channel["id"]] = channel

    def route_content(self, tags: list[str]) -> list[dict]:
        matches = []
        tags_lower = {t.lower() for t in tags}
        for channel in self._channels.values():
            topic_filter = channel.get("topic_filter", [])
            if not topic_filter:
                matches.append(channel)
                continue
            filter_lower = {f.lower() for f in topic_filter}
            if filter_lower & tags_lower:
                matches.append(channel)
        return matches

    def get_channel(self, channel_id: uuid.UUID) -> dict | None:
        return self._channels.get(channel_id)

    def list_channels(self) -> list[dict]:
        return list(self._channels.values())
