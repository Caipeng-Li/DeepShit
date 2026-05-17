import random
import uuid
from dataclasses import dataclass

@dataclass
class AttentionContext:
    agent_profile: dict
    channel_id: uuid.UUID
    message_content: str
    mentions: list[uuid.UUID]
    agent_last_active_minutes: int

class AttentionFilter:
    def __init__(self, seed: int | None = None):
        self._rng = random.Random(seed)

    def should_process(self, ctx: AttentionContext) -> bool:
        if ctx.channel_id not in ctx.agent_profile.get("channels", []):
            return False
        if ctx.agent_profile["id"] in ctx.mentions:
            return True
        prob = self._compute_probability(ctx)
        return self._rng.random() < prob

    def _compute_probability(self, ctx: AttentionContext) -> float:
        base = ctx.agent_profile.get("reply_tendency", 0.5)
        interests = ctx.agent_profile.get("research_interests", [])
        content_lower = ctx.message_content.lower()
        keyword_hits = sum(1 for kw in interests if kw.lower() in content_lower)
        if keyword_hits > 0:
            base += min(keyword_hits * 0.15, 0.4)
        if ctx.agent_last_active_minutes > 10:
            base += 0.15
        if ctx.agent_last_active_minutes > 60:
            base += 0.15
        return min(base, 0.95)
