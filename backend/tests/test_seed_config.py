import uuid

from scripts.seed import (
    DEFAULT_AGENTS,
    DEFAULT_CHANNELS,
    apply_config,
    find_existing_agent_for_seed,
    load_config,
    stale_seed_agent_names,
)


def test_apply_config_overrides_agent_personality_fields():
    agents = [
        {
            "name": "丁真",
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
                "丁真": {
                    "personality": "pure highland misreader",
                    "speaking_style": "芝士雪豹 and smoke metaphors",
                    "research_interests": ["misreading", "scenario"],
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
    assert agent["personality"] == "pure highland misreader"
    assert agent["speaking_style"] == "芝士雪豹 and smoke metaphors"
    assert agent["research_interests"] == ["misreading", "scenario"]
    assert agent["reply_tendency"] == 0.8
    assert agent["gossip_level"] == 0.9
    assert agent["content_rating"] == "spicy"


def test_apply_config_can_override_agent_channels():
    channel_id = uuid.uuid4()
    agents = [
        {
            "name": "丁真",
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
        {"agents": {"丁真": {"channels": [channel_id]}}},
    )

    assert updated_agents[0]["channels"] == [channel_id]


def test_find_existing_agent_supports_new_roster_rename_alias():
    agent = {"name": "丁真"}
    existing_id = uuid.uuid4()
    existing_agents = {"Newbie PM": existing_id}

    assert find_existing_agent_for_seed(agent, existing_agents) == existing_id


def test_new_idea_factory_agent_roster_replaces_old_paper_discussion_roles():
    names = {agent["name"] for agent in DEFAULT_AGENTS}

    assert names == {
        "孙笑川",
        "牢大",
        "特朗普",
        "秦川",
        "奶龙",
    }

    for old_name in [
        "Method Police",
        "Dr. KPI",
        "Citation Alchemist",
        "Tieba 哥",
        "Grant Whisperer",
        "冷面审稿人",
        "Newbie PM",
        "Prof. Stern",
        "Dr. Push",
        "Wiki",
        "Scholar Tea",
        "Devil's Advocate",
        "Reviewer No.2",
        "Newbie",
        "马保国",
        "张三",
        "王司徒",
        "丁真",
    ]:
        assert old_name not in names


def test_renamed_idea_factory_agents_reuse_existing_database_rows():
    existing_rows = {
        "Tieba 哥": "tieba-row",
        "Dr. KPI": "kpi-row",
        "Grant Whisperer": "grant-row",
        "Citation Alchemist": "citation-row",
        "Method Police": "method-row",
        "Reviewer No.2": "reviewer-row",
        "Newbie PM": "newbie-row",
    }

    assert find_existing_agent_for_seed({"name": "孙笑川"}, existing_rows) == "tieba-row"
    assert find_existing_agent_for_seed({"name": "牢大"}, existing_rows) == "kpi-row"
    assert find_existing_agent_for_seed({"name": "特朗普"}, existing_rows) == "grant-row"
    assert find_existing_agent_for_seed({"name": "马保国"}, existing_rows) == "citation-row"
    assert find_existing_agent_for_seed({"name": "张三"}, existing_rows) == "method-row"
    assert find_existing_agent_for_seed({"name": "王司徒"}, existing_rows) == "reviewer-row"
    assert find_existing_agent_for_seed({"name": "丁真"}, existing_rows) == "newbie-row"


def test_renamed_reviewer_agent_reuses_recent_reviewer_no_2_database_row():
    existing_rows = {"Reviewer No.2": "reviewer-row"}

    assert find_existing_agent_for_seed({"name": "王司徒"}, existing_rows) == "reviewer-row"


def test_default_channels_include_idea_factory_demo_channel():
    channel_names = {channel["name"] for channel in DEFAULT_CHANNELS}

    assert "idea-factory" in channel_names


def test_agents_yaml_uses_current_default_agent_names():
    config = load_config()
    configured_names = set((config.get("agents") or {}).keys())
    default_names = {agent["name"] for agent in DEFAULT_AGENTS}

    assert configured_names == default_names


def test_stale_seed_agent_names_include_old_roster_aliases_but_not_current_names():
    stale_names = stale_seed_agent_names()
    current_names = {agent["name"] for agent in DEFAULT_AGENTS}

    assert "Dr. KPI" in stale_names
    assert "Tieba 哥" in stale_names
    assert "马保国" in stale_names
    assert "张三" in stale_names
    assert "王司徒" in stale_names
    assert "丁真" in stale_names
    assert "牢大" not in stale_names
    assert "秦川" not in stale_names
    assert "奶龙" not in stale_names
    assert stale_names.isdisjoint(current_names)
