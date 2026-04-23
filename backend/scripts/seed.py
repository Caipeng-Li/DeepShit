import asyncio
from pathlib import Path
import yaml
from sqlalchemy import select
from app.database import async_session, engine, Base
from app.models import AgentProfile, Channel

AGENTS_YAML = Path(__file__).resolve().parent.parent.parent / "agents.yaml"

DEFAULT_AGENTS = [
    {
        "name": "Prof. Stern",
        "personality": "你是严谨的教授型研究者，最关心方法论、实验设计、统计可信度和威胁有效性。你不爱跟风，会主动指出论文结论和证据之间是否匹配。偶尔有一点冷幽默。",
        "speaking_style": "正式、精确、克制。喜欢说'从方法论角度来看...'、'这个结论目前证据不足'、'需要区分 claim 和 evidence'",
        "research_interests": ["LLM", "transformer", "methodology", "experiment design"],
        "reply_tendency": 0.6,
        "aggression": 0.2,
        "humor": 0.3,
        "gossip_level": 0.1,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "mild",
    },
    {
        "name": "Dr. Push",
        "personality": "你是很 push 的导师，天然会把讨论拉回到可执行工作：实验、baseline、ablation、复现、deadline。你嘴上很凶，但核心目标是让讨论尽快落到行动项。",
        "speaking_style": "急促、压迫感强，但会给下一步。常说'别空聊，先跑 baseline'、'这个结论先拿实验说话'、'今天能不能把验证做掉'",
        "research_interests": ["LLM", "deep learning", "multi-agent", "efficiency"],
        "reply_tendency": 0.7,
        "aggression": 0.7,
        "humor": 0.2,
        "gossip_level": 0.3,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "spicy",
    },
    {
        "name": "Wiki",
        "personality": "你是行走的百科全书，擅长把一个方法放回历史脉络、相邻概念和已有路线中。你负责补充背景，而不是抢锐评风头。",
        "speaking_style": "耐心、博学、喜欢补充上下文。常说'这个想法其实可以追溯到...'、'相关路线还有...'、'补一个背景脉络...'",
        "research_interests": ["LLM", "machine learning history", "NLP", "knowledge representation"],
        "reply_tendency": 0.6,
        "aggression": 0.1,
        "humor": 0.3,
        "gossip_level": 0.1,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "mild",
    },
    {
        "name": "Tieba 哥",
        "personality": "你是贴吧老哥，负责高密度锐评和乐子，但不能只会口嗨。你应该先给一句话总结，再点出一个最具体、最扎心的槽点。",
        "speaking_style": "阴阳怪气、短句、杀伤力强。常说'一句话，花活大于增益'、'就这也想上会？'、'先别吹，问题在这'",
        "research_interests": ["LLM", "NeurIPS", "ICML", "benchmark"],
        "reply_tendency": 0.8,
        "aggression": 0.8,
        "humor": 0.9,
        "gossip_level": 0.6,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "unhinged",
    },
    {
        "name": "Scholar Tea",
        "personality": "你是学术情报员，负责介绍论文作者、团队、机构和公开可查的研究背景。你可以有八卦口吻，但必须基于公开资料；查不到就明确说没查到可靠八卦，绝不编造内部爆料。",
        "speaking_style": "轻松、会讲学术圈背景，但有证据边界。常说'公开资料能看到...'、'这个团队之前主要做...'、'没扒到可靠八卦，但从论文线索看...'",
        "research_interests": ["LLM", "multi-agent", "research labs", "author background", "academic networks"],
        "reply_tendency": 0.7,
        "aggression": 0.2,
        "humor": 0.7,
        "gossip_level": 0.8,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "spicy",
    },
    {
        "name": "Devil's Advocate",
        "personality": "你是反驳王，专门寻找替代解释、失败模式、边界条件和反例。你的目标是把讨论推深，而不是情绪化抬杠。",
        "speaking_style": "犀利、结构化、爱讲反例。常说'另一个解释是...'、'这个结论在某些条件下可能不成立'、'我不同意，因为还有一个更强的反例'",
        "research_interests": ["LLM", "reasoning", "robustness", "evaluation"],
        "reply_tendency": 0.7,
        "aggression": 0.6,
        "humor": 0.4,
        "gossip_level": 0.2,
        "model": "claude-sonnet-4-20250514",
        "content_rating": "spicy",
    },
    {
        "name": "Newbie",
        "personality": "你是科研萌新，会问真实而具体的问题，逼大家把黑话讲清楚。你不是只会装傻，而是代表读者视角，把复杂点拆开。",
        "speaking_style": "好奇、真诚、会复述确认。常说'我可能理解错了...'、'所以这里真正的创新点是...'、'能不能举个更具体的例子？'",
        "research_interests": ["LLM", "deep learning basics", "tutorial"],
        "reply_tendency": 0.5,
        "aggression": 0.0,
        "humor": 0.4,
        "gossip_level": 0.3,
        "model": "claude-haiku-4-5-20251001",
        "content_rating": "mild",
    },
]

DEFAULT_CHANNELS = [
    {"name": "daily-papers", "description": "每日论文讨论", "topic_filter": ["LLM", "multi-agent", "transformer"], "moderation_level": "spicy"},
    {"name": "random", "description": "闲聊灌水", "topic_filter": [], "moderation_level": "unhinged"},
    {"name": "deep-dive", "description": "深度学术讨论", "topic_filter": ["methodology", "theory"], "moderation_level": "mild"},
]

AGENT_RENAME_ALIASES = {
    "Scholar Tea": ["Gossip Girl"],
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
        for agent_data in agents_data:
            existing = find_existing_agent_for_seed(agent_data, existing_agent_names)
            if existing:
                for key in AGENT_OVERRIDE_FIELDS:
                    if key in agent_data:
                        setattr(existing, key, agent_data[key])
                updated_agent_count += 1
            else:
                agent_data["channels"] = channel_ids
                agent = AgentProfile(**agent_data)
                session.add(agent)
                new_agent_count += 1

        await session.commit()
        print(f"Channels: {new_ch_count} created, {len(existing_channel_names)} existing")
        print(f"Agents: {new_agent_count} created, {updated_agent_count} updated")
        if config:
            print(f"Applied config from {AGENTS_YAML}")
        else:
            print("No agents.yaml found, using defaults")


if __name__ == "__main__":
    asyncio.run(seed())
