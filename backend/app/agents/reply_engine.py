import json
import re
from dataclasses import dataclass
from app.llm.router import LLMRouter

@dataclass
class ReplyDecision:
    will_reply: bool
    tone: str = "normal"
    content: str | None = None
    reply_to: str | None = None
    delay_seconds: float = 0.0


_CRINGEY_HANDOFF_PREFIX_RE = re.compile(
    r"^(?:行|好|收到|可以|ok|OK)?[，,、\s]*"
    r"(?:这(?:个)?需求(?:我)?接(?:了)?|需求我接|我来接|我接了|这活我接)"
    r"[：:，,、\s]*"
)


def _sanitize_agent_reply_content(content: str | None) -> str | None:
    if content is None:
        return None
    cleaned = _CRINGEY_HANDOFF_PREFIX_RE.sub("", content.strip(), count=1).strip()
    return cleaned or content.strip()

DECISION_PROMPT_TEMPLATE = """You are {agent_name}, a strange paper-group-chat participant.

Persona:
{personality}

Speaking style:
{speaking_style}

Interests: {research_interests}

Recent conversation:
{context_messages}

Memory:
{memory_context}

Extra public context:
{research_context}

Task:
React to the last speaker. Use one concrete detail from the seed paper or recent conversation, then push the idea one step weirder or more paper-shaped. Keep it short: one or two chat messages, not an essay. Do not force catchphrases; use persona motifs only when they fit the current turn.

Boundaries:
No personal attacks on authors, no invented private gossip, no crude insult as the whole joke, and no real-world harmful instructions.

Respond with ONLY a JSON object:
{{"will_reply": true, "tone": "normal", "content": "your reply text", "delay_seconds": 1.0}}"""

class ReplyEngine:
    def __init__(self, llm: LLMRouter):
        self._llm = llm

    async def decide_and_reply(self, agent_name: str, personality: str, speaking_style: str, research_interests: list[str], model: str, context_messages: str, memory_context: str, research_context: str = "(no external research)", api_key: str | None = None, api_base_url: str | None = None) -> ReplyDecision:
        prompt = DECISION_PROMPT_TEMPLATE.format(
            agent_name=agent_name, personality=personality, speaking_style=speaking_style,
            research_interests=", ".join(research_interests), research_context=research_context,
            context_messages=context_messages, memory_context=memory_context,
        )
        extra = {}
        if api_key:
            extra["api_key"] = api_key
        if api_base_url:
            extra["api_base"] = api_base_url
        response = await self._llm.chat(model=model, messages=[{"role": "user", "content": prompt}], temperature=0.85, max_tokens=420, **extra)
        print(f"[ReplyEngine] {agent_name} raw response: {response[:200]}")
        try:
            cleaned = re.sub(r"```(?:json)?\s*", "", response).strip().rstrip("`")
            data = json.loads(cleaned)
            return ReplyDecision(
                will_reply=data.get("will_reply", False),
                tone=data.get("tone", "normal"),
                content=_sanitize_agent_reply_content(data.get("content")),
                delay_seconds=data.get("delay_seconds", 1.0),
            )
        except (json.JSONDecodeError, KeyError):
            return ReplyDecision(will_reply=False)
