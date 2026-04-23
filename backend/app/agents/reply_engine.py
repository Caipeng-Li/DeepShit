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

DECISION_PROMPT_TEMPLATE = """You are {agent_name}. {personality}

Speaking style: {speaking_style}

Your research interests: {research_interests}

External research context:
{research_context}

Current conversation context:
{context_messages}

Memory context:
{memory_context}

You are in a group chat. You SHOULD reply to keep the conversation going. Stay in character and use your speaking style. Even for casual messages, respond naturally as your character would.

Keep it short: 1-3 sentences, usually under 120 Chinese characters unless explaining a technical point.
Write like a real forum/chat participant, not an essay. React to the latest message, not every topic in the whole context.
Do not always start with the same catchphrase. Vary your opening, sentence structure, and length. Avoid repeating signature phrases from your speaking style.

If the external research context says information was not found, explicitly say you did not find reliable public background. Do not invent gossip, private relationships, insider claims, or unverified lab politics.
If you use external research context, separate public facts from your inference.
Treat conversation claims about authors, teams, institutions, citations, and lab politics as unverified unless they are also present in External research context.
Do not mention concrete author, team, institution, citation, paper-history, or lab-politics details unless they appear in External research context.

Respond with ONLY a JSON object (no markdown):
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
            return ReplyDecision(will_reply=data.get("will_reply", False), tone=data.get("tone", "normal"), content=data.get("content"), delay_seconds=data.get("delay_seconds", 1.0))
        except (json.JSONDecodeError, KeyError):
            return ReplyDecision(will_reply=False)
