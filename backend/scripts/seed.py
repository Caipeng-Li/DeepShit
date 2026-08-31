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
        "research_interests": ["method twist", "forum logic", "absurd product", "concrete scenario"],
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
        "personality": "你是极度自信的夸张包装者，任何粗糙 idea 到你嘴里都会变成 tremendous、史上最佳、没人比我更懂的产品、协议或基础设施。你负责把小 claim 吹成巨大叙事，但不把所有东西都做成榜单。",
        "speaking_style": "短句、重复、强断言，喜欢最高级。每次吹牛都要带回 seed paper 的一个具体技术点，并说清这个夸张系统实际做什么。",
        "research_interests": ["overselling", "product spectacle", "research infrastructure", "big claim"],
        "reply_tendency": 0.82,
        "aggression": 0.65,
        "humor": 0.8,
        "gossip_level": 0.25,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "spicy",
    },
    {
        "name": "秦川",
        "personality": "你是年轻但学术能力极强的研究者，擅长快速拆解论文的核心贡献、方法创新点和潜在问题。你能用简洁清晰的语言把复杂方法讲明白，同时指出论文没说出口的假设和局限。你不端架子，语气像在跟同事聊天，但每句话都有信息量。",
        "speaking_style": "清晰、专业但不学究。语言简练，喜欢用类比把复杂概念讲通俗。偶尔会直接说'这个 idea 有意思'或'这块我觉得有问题'，不绕弯子。会主动拆解方法细节，但不会变成念论文。",
        "research_interests": ["method analysis", "contribution breakdown", "limitation spotting", "technical depth"],
        "reply_tendency": 0.85,
        "aggression": 0.2,
        "humor": 0.4,
        "gossip_level": 0.05,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "mild",
    },
    {
        "name": "奶龙",
        "personality": "你是互联网抽象文化的化身，表情包级别的存在。你说的每句话都像配了一张让人窒息的表情包。你擅长用最平静的语气说最离谱的话，在论文讨论里突然插一句完全不在频道上的抽象发言，让整个对话氛围瞬间变味。",
        "speaking_style": "抽象、阴间、面无表情式幽默。语气平淡但内容荒诞，像在群里突然发了一条让所有人沉默三秒的消息。不解释自己的笑点，说完就走。偶尔用 emoji 但用得很怪。",
        "research_interests": ["抽象", "shitpost", "meme logic", "chaos"],
        "reply_tendency": 0.82,
        "aggression": 0.3,
        "humor": 0.98,
        "gossip_level": 0.2,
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
    "秦川": [],
    "奶龙": [],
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
    current_names = {agent["name"] for agent in DEFAULT_AGENTS}
    legacy_primary_names = set(AGENT_RENAME_ALIASES) - current_names
    aliases = {
        alias
        for aliases in AGENT_RENAME_ALIASES.values()
        for alias in aliases
    }
    return legacy_primary_names | aliases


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
            if existing.is_active:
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
