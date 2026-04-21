from app.models import User, Channel, Message, ContentItem, AgentProfile, AgentMemory

def test_user_model_exists():
    assert User.__tablename__ == "users"

def test_channel_model_exists():
    assert Channel.__tablename__ == "channels"

def test_message_model_exists():
    assert Message.__tablename__ == "messages"
    assert "channel_id" in Message.__table__.columns.keys()

def test_content_item_model_exists():
    assert ContentItem.__tablename__ == "content_items"

def test_agent_profile_model_exists():
    assert AgentProfile.__tablename__ == "agent_profiles"
    cols = AgentProfile.__table__.columns.keys()
    assert "personality" in cols
    assert "reply_tendency" in cols

def test_agent_memory_model_exists():
    assert AgentMemory.__tablename__ == "agent_memories"
    assert "importance" in AgentMemory.__table__.columns.keys()
