import uuid
import pytest
from app.agents.attention_filter import AttentionFilter, AttentionContext

@pytest.fixture
def agent_profile():
    return {
        "id": uuid.uuid4(),
        "research_interests": ["LLM", "transformer", "attention"],
        "reply_tendency": 0.5,
        "channels": [],
    }

def test_skip_if_not_in_channel(agent_profile):
    channel_id = uuid.uuid4()
    agent_profile["channels"] = []
    ctx = AttentionContext(agent_profile=agent_profile, channel_id=channel_id, message_content="hello", mentions=[], agent_last_active_minutes=10)
    f = AttentionFilter(seed=42)
    assert f.should_process(ctx) is False

def test_must_process_if_mentioned(agent_profile):
    channel_id = uuid.uuid4()
    agent_profile["channels"] = [channel_id]
    ctx = AttentionContext(agent_profile=agent_profile, channel_id=channel_id, message_content="hello @agent", mentions=[agent_profile["id"]], agent_last_active_minutes=10)
    f = AttentionFilter(seed=42)
    assert f.should_process(ctx) is True

def test_keyword_boost(agent_profile):
    channel_id = uuid.uuid4()
    agent_profile["channels"] = [channel_id]
    agent_profile["reply_tendency"] = 0.1
    ctx_match = AttentionContext(agent_profile=agent_profile, channel_id=channel_id, message_content="This paper proposes a new LLM architecture with transformer blocks", mentions=[], agent_last_active_minutes=10)
    ctx_nomatch = AttentionContext(agent_profile=agent_profile, channel_id=channel_id, message_content="I like pizza", mentions=[], agent_last_active_minutes=10)
    f = AttentionFilter(seed=42)
    match_scores = [f._compute_probability(ctx_match) for _ in range(10)]
    nomatch_scores = [f._compute_probability(ctx_nomatch) for _ in range(10)]
    assert sum(match_scores) / 10 > sum(nomatch_scores) / 10
