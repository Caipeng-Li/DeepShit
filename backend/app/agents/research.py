import re
from typing import Any

import httpx

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
DUCKDUCKGO_URL = "https://api.duckduckgo.com/"
NO_RELIABLE_CONTEXT = (
    "No reliable public background found. Tell the chat you did not find reliable gossip; "
    "do not invent gossip, private relationships, insider claims, or unverified lab politics."
)


class AgentResearcher:
    def __init__(self, client: Any | None = None):
        self._client = client or httpx.AsyncClient()
        self._owns_client = client is None

    def extract_title(self, context: str) -> str | None:
        markdown_title = re.search(r"\*\*(.+?)\*\*", context, flags=re.DOTALL)
        if markdown_title:
            return " ".join(markdown_title.group(1).split())

        arxiv_title = re.search(r"title[:：]\s*(.+)", context, flags=re.IGNORECASE)
        if arxiv_title:
            return arxiv_title.group(1).strip()

        return None

    async def research(self, context: str) -> str:
        title = self.extract_title(context)
        if not title:
            return NO_RELIABLE_CONTEXT

        academic_context = await self._lookup_openalex(title)
        if academic_context:
            return academic_context

        web_context = await self._lookup_web_summary(title)
        if web_context:
            return web_context

        return NO_RELIABLE_CONTEXT

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _lookup_openalex(self, title: str) -> str | None:
        try:
            response = await self._client.get(
                OPENALEX_WORKS_URL,
                params={"search": title, "per-page": 1},
                timeout=8,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return None

        results = payload.get("results") or []
        if not results:
            return None

        work = results[0]
        authorships = work.get("authorships") or []
        authors = []
        institutions = []
        for authorship in authorships[:6]:
            author = authorship.get("author") or {}
            if author.get("display_name"):
                authors.append(author["display_name"])
            for institution in authorship.get("institutions") or []:
                name = institution.get("display_name")
                if name and name not in institutions:
                    institutions.append(name)

        lines = [
            "Academic source: OpenAlex",
            f"Matched work: {work.get('title') or title}",
        ]
        if authors:
            lines.append(f"Authors: {', '.join(authors)}")
        if institutions:
            lines.append(f"Institutions: {', '.join(institutions[:5])}")
        if work.get("publication_year"):
            lines.append(f"Publication year: {work['publication_year']}")
        if work.get("cited_by_count") is not None:
            lines.append(f"Impact signal: {work['cited_by_count']} citations")
        lines.append("Use only these public facts. If you add interpretation, label it as inference.")
        return "\n".join(lines)

    async def _lookup_web_summary(self, title: str) -> str | None:
        try:
            response = await self._client.get(
                DUCKDUCKGO_URL,
                params={"q": title, "format": "json", "no_html": 1, "skip_disambig": 1},
                timeout=8,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return None

        abstract = payload.get("AbstractText")
        source = payload.get("AbstractSource")
        url = payload.get("AbstractURL")
        if not abstract:
            return None

        lines = [
            "Web source: DuckDuckGo Instant Answer",
            f"Summary: {abstract}",
        ]
        if source:
            lines.append(f"Source name: {source}")
        if url:
            lines.append(f"Source URL: {url}")
        lines.append("Use only these public facts. If you add interpretation, label it as inference.")
        return "\n".join(lines)
