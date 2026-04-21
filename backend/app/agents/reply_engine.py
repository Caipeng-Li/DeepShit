import json
from dataclasses import dataclass
from app.llm.router import LLMRouter

@dataclass
class ReplyDecision:
    will_reply: bool
    tone: str = "normal"
    content: str | None = None
    reply_to: str | None = None
    delay_seconds: float = 0.0

DECISION_PROMPT_TEMPLATE = """You are {agent_name}. {personality}

Speaking style: {speaking_style}

Your research interests: {research_interests}

Current conversation context:
{context_messages}

Memory context:
{memory_context}

Decide whether to reply to this conversation. Consider:
- Is the topic relevant to your interests?
- Does your personality want to engage here?
- Have you been quiet too long?

Respond with ONLY a JSON object (no markdown):
{{"will_reply": true, "tone": "normal", "content": "your reply text or null if will_reply is false", "delay_seconds": 1.0}}"""

class ReplyEngine:
    def __init__(self, llm: LLMRouter):
        self._llm = llm

    async def decide_and_reply(self, agent_name: str, personality: str, speaking_style: str, research_interests: list[str], model: str, context_messages: str, memory_context: str) -> ReplyDecision:
        prompt = DECISION_PROMPT_TEMPLATE.format(
            agent_name=agent_name, personality=personality, speaking_style=speaking_style,
            research_interests=", ".join(research_interests), context_messages=context_messages, memory_context=memory_context,
        )
        response = await self._llm.chat(model=model, messages=[{"role": "user", "content": prompt}], temperature=0.8)
        try:
            data = json.loads(response)
            return ReplyDecision(will_reply=data.get("will_reply", False), tone=data.get("tone", "normal"), content=data.get("content"), delay_seconds=data.get("delay_seconds", 1.0))
        except (json.JSONDecodeError, KeyError):
            return ReplyDecision(will_reply=False)
