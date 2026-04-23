import uuid

from scripts.seed import apply_config, find_existing_agent_for_seed


def test_apply_config_overrides_agent_personality_fields():
    agents = [
        {
            "name": "Scholar Tea",
            "personality": "old",
            "speaking_style": "old style",
            "research_interests": ["old"],
            "reply_tendency": 0.1,
            "aggression": 0.1,
            "humor": 0.1,
            "gossip_level": 0.1,
            "model": "old-model",
            "content_rating": "mild",
        }
    ]

    updated_agents, _ = apply_config(
        agents,
        [],
        {
            "agents": {
                "Scholar Tea": {
                    "personality": "public academic intel only",
                    "speaking_style": "cited tea",
                    "research_interests": ["authors", "labs"],
                    "reply_tendency": 0.8,
                    "aggression": 0.2,
                    "humor": 0.7,
                    "gossip_level": 0.9,
                    "content_rating": "spicy",
                }
            }
        },
    )

    agent = updated_agents[0]
    assert agent["personality"] == "public academic intel only"
    assert agent["speaking_style"] == "cited tea"
    assert agent["research_interests"] == ["authors", "labs"]
    assert agent["reply_tendency"] == 0.8
    assert agent["gossip_level"] == 0.9
    assert agent["content_rating"] == "spicy"


def test_find_existing_agent_supports_gossip_girl_rename_alias():
    scholar = {"name": "Scholar Tea"}
    existing_id = uuid.uuid4()
    existing_agents = {"Gossip Girl": existing_id}

    assert find_existing_agent_for_seed(scholar, existing_agents) == existing_id
