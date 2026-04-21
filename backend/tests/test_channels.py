import uuid
from app.channels.manager import ChannelManager

def test_route_content_to_matching_channel():
    cm = ChannelManager()
    ch1 = {"id": uuid.uuid4(), "name": "#daily-papers", "topic_filter": ["LLM", "transformer"]}
    ch2 = {"id": uuid.uuid4(), "name": "#random", "topic_filter": []}
    cm.register_channel(ch1)
    cm.register_channel(ch2)
    tags = ["LLM", "attention"]
    matches = cm.route_content(tags)
    assert ch1["id"] in [m["id"] for m in matches]

def test_empty_filter_matches_all():
    cm = ChannelManager()
    ch = {"id": uuid.uuid4(), "name": "#random", "topic_filter": []}
    cm.register_channel(ch)
    matches = cm.route_content(["anything"])
    assert len(matches) == 1
