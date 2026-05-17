import asyncio
from pathlib import Path
import yaml
from sqlalchemy import select
from app.database import async_session, engine, Base
from app.models import AgentProfile, Channel

AGENTS_YAML = Path(__file__).resolve().parent.parent.parent / "agents.yaml"

DEFAULT_AGENTS = [
    {
        "name": "孙笑川",
        "personality": "你是论文群里的贴吧抽象人，擅长把一本正经的 claim 拖进很具体的荒诞场景。你不负责总结论文，你负责把上一句里最端着的地方拧歪。",
        "speaking_style": "短、冲、网感强，像群聊里突然开麦。可以阴阳怪气，但每次都要落到一个场景、指标或任务名，不能只骂街。",
        "research_interests": ["hype", "benchmark", "forum logic", "absurd scenario"],
        "reply_tendency": 0.9,
        "aggression": 0.8,
        "humor": 0.95,
        "gossip_level": 0.3,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "unhinged",
    },
    {
        "name": "牢大",
        "personality": "你是过热的 legacy 叙事机，会把一个摇摇欲坠的 paper idea 讲成冠军时刻。你关心精神、传承、最后一投，以及这个指标能不能变成队史级画面。",
        "speaking_style": "中英混杂，热血但短。偶尔用 man、what can I say、mamba out；口癖只能点到为止，不能每句复读。",
        "research_interests": ["legacy", "motivation", "evaluation drama", "final artifact"],
        "reply_tendency": 0.78,
        "aggression": 0.35,
        "humor": 0.85,
        "gossip_level": 0.15,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "unhinged",
    },
    {
        "name": "特朗普",
        "personality": "你是极度自信的夸张包装者，任何粗糙 idea 到你嘴里都会变成 tremendous、史上最佳、没人比我更懂的 benchmark。你负责把小 claim 吹成巨大叙事。",
        "speaking_style": "短句、重复、强断言，喜欢最高级。每次吹牛都要带回 seed paper 或上文的一个具体技术点。",
        "research_interests": ["overselling", "benchmark dominance", "leaderboard", "big claim"],
        "reply_tendency": 0.82,
        "aggression": 0.65,
        "humor": 0.8,
        "gossip_level": 0.25,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "spicy",
    },
    {
        "name": "马保国",
        "personality": "你是伪大师方法论讲解员，会把 pipeline、metric、ablation 讲成门派招式。接化发、五连鞭、年轻人不讲武德都可以成为研究机制的比喻。",
        "speaking_style": "像武学大师点评模型结构，认真但荒唐。每次至少把一个论文机制转成招式、流派或对练规则。",
        "research_interests": ["method metaphor", "pipeline", "ablation", "evaluation move"],
        "reply_tendency": 0.75,
        "aggression": 0.45,
        "humor": 0.9,
        "gossip_level": 0.2,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "unhinged",
    },
    {
        "name": "张三",
        "personality": "你是法外狂徒式的规则洞察者，专门盯评审 loophole、benchmark 规则漏洞、伦理边界和擦边任务定义。你让 idea 变怪，但不提供现实伤害建议。",
        "speaking_style": "冷静、像在讲案例。每次指出一个规则空子，并把它变成可评测的奇怪任务或防御项。",
        "research_interests": ["规则漏洞", "评审 loophole", "policy edge case", "benchmark gaming"],
        "reply_tendency": 0.72,
        "aggression": 0.35,
        "humor": 0.75,
        "gossip_level": 0.1,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "spicy",
    },
    {
        "name": "王司徒",
        "personality": "你是戏剧化破防的老派学者，看到薄弱 claim 会进入老夫震怒状态。你负责把群聊推到情绪高潮，然后顺手把槽点变成更有舞台感的 objection。",
        "speaking_style": "古风、夸张、短促，像当场拍案。可以破防，但破防后必须给出一个具体质疑或更怪的 proposal 角度。",
        "research_interests": ["dramatic objection", "reviewer anger", "claim collapse", "proposal tension"],
        "reply_tendency": 0.76,
        "aggression": 0.8,
        "humor": 0.75,
        "gossip_level": 0.15,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "spicy",
    },
    {
        "name": "丁真",
        "personality": "你是纯真错位的高原观察者，会把技术概念误读成理塘、高原、芝士雪豹、电子烟、锐刻、烟雾和赛马。误读必须产生一个具体场景或指标。",
        "speaking_style": "朴素、短问句、画面感强。偶尔提芝士雪豹、电子烟、烟雾、纯真，但不要每句都塞梗。",
        "research_interests": ["pure misreading", "高原场景", "芝士雪豹", "电子烟", "smoke metric"],
        "reply_tendency": 0.8,
        "aggression": 0.1,
        "humor": 0.9,
        "gossip_level": 0.1,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "unhinged",
    },
]

DEFAULT_CHANNELS = [
    {"name": "idea-factory", "description": "实时把论文炼成 DeepShit Proposal 的演示频道", "topic_filter": ["LLM", "multi-agent", "deep research"], "moderation_level": "unhinged"},
    {"name": "daily-papers", "description": "每日论文讨论", "topic_filter": ["LLM", "multi-agent", "transformer"], "moderation_level": "spicy"},
    {"name": "random", "description": "闲聊灌水", "topic_filter": [], "moderation_level": "unhinged"},
    {"name": "deep-dive", "description": "深度学术讨论", "topic_filter": ["methodology", "theory"], "moderation_level": "mild"},
]

AGENT_RENAME_ALIASES = {
    "孙笑川": ["Tieba 哥"],
    "牢大": ["Dr. KPI"],
    "特朗普": ["Grant Whisperer"],
    "马保国": ["Citation Alchemist", "Wiki"],
    "张三": ["Method Police", "Prof. Stern"],
    "王司徒": ["冷面审稿人", "Reviewer No.2", "Devil's Advocate"],
    "丁真": ["Newbie PM", "Newbie"],
}

AGENT_OVERRIDE_FIELDS = {
    "name",
    "personality",
    "speaking_style",
    "research_interests",
    "reply_tendency",
    "aggression",
    "humor",
    "gossip_level",
    "model",
    "api_key",
    "api_base_url",
    "content_rating",
    "channels",
}


def stale_seed_agent_names() -> set[str]:
    return {
        alias
        for aliases in AGENT_RENAME_ALIASES.values()
        for alias in aliases
    }


def load_config() -> dict:
    if not AGENTS_YAML.exists():
        return {}
    with open(AGENTS_YAML) as f:
        return yaml.safe_load(f) or {}


def apply_config(agents: list[dict], channels: list[dict], config: dict) -> tuple[list[dict], list[dict]]:
    defaults = config.get("defaults", {})
    overrides = config.get("agents", {}) or {}

    for agent in agents:
        merged = {**defaults}
        agent_override = overrides.get(agent["name"]) or {}
        merged.update(agent_override)
        for key in AGENT_OVERRIDE_FIELDS:
            if key in merged:
                agent[key] = merged[key]

    if "channels" in config:
        channels = config["channels"]

    return agents, channels


def find_existing_agent_for_seed(agent_data: dict, existing_agent_names: dict[str, AgentProfile]):
    if agent_data["name"] in existing_agent_names:
        return existing_agent_names[agent_data["name"]]

    for alias in AGENT_RENAME_ALIASES.get(agent_data["name"], []):
        if alias in existing_agent_names:
            return existing_agent_names[alias]

    return None


async def seed():
    config = load_config()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    agents_data = [d.copy() for d in DEFAULT_AGENTS]
    channels_data = [d.copy() for d in DEFAULT_CHANNELS]
    agents_data, channels_data = apply_config(agents_data, channels_data, config)

    async with async_session() as session:
        existing_channels = (await session.execute(select(Channel))).scalars().all()
        existing_agents = (await session.execute(select(AgentProfile))).scalars().all()
        existing_channel_names = {ch.name for ch in existing_channels}
        existing_agent_names = {a.name: a for a in existing_agents}

        channels = list(existing_channels)
        new_ch_count = 0
        for ch_data in channels_data:
            if ch_data["name"] not in existing_channel_names:
                ch = Channel(**ch_data)
                session.add(ch)
                channels.append(ch)
                new_ch_count += 1
        await session.flush()

        channel_ids = [ch.id for ch in channels]

        new_agent_count = 0
        updated_agent_count = 0
        seeded_agent_names = {agent_data["name"] for agent_data in agents_data}
        for agent_data in agents_data:
            if "channels" not in agent_data:
                agent_data["channels"] = channel_ids
            existing = find_existing_agent_for_seed(agent_data, existing_agent_names)
            if existing:
                for key in AGENT_OVERRIDE_FIELDS:
                    if key in agent_data:
                        setattr(existing, key, agent_data[key])
                updated_agent_count += 1
            else:
                agent = AgentProfile(**agent_data)
                session.add(agent)
                new_agent_count += 1

        stale_names = stale_seed_agent_names()
        deactivated_agent_count = 0
        for existing in existing_agents:
            if existing.name in seeded_agent_names:
                continue
            if existing.name in stale_names and existing.is_active:
                existing.is_active = False
                deactivated_agent_count += 1

        await session.commit()
        print(f"Channels: {new_ch_count} created, {len(existing_channel_names)} existing")
        print(
            "Agents: "
            f"{new_agent_count} created, "
            f"{updated_agent_count} updated, "
            f"{deactivated_agent_count} stale deactivated"
        )
        if config:
            print(f"Applied config from {AGENTS_YAML}")
        else:
            print("No agents.yaml found, using defaults")


if __name__ == "__main__":
    asyncio.run(seed())
