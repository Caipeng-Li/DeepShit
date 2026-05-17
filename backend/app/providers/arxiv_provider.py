import arxiv
from app.providers.base import ContentProvider, ContentItemData


def _keyword_clause(keyword: str) -> str:
    escaped = keyword.strip().replace('"', r'\"')
    if not escaped:
        return ""
    if any(char.isspace() for char in escaped):
        escaped = f'"{escaped}"'
    return f"abs:{escaped}"

class ArxivProvider(ContentProvider):
    name = "arxiv"

    async def fetch(self, filters: dict) -> list[ContentItemData]:
        keywords = filters.get("keywords", [])
        max_results = filters.get("max_results", 20)
        clauses = [_keyword_clause(keyword) for keyword in keywords]
        clauses = [clause for clause in clauses if clause]
        query = " OR ".join(clauses) if clauses else "cat:cs.AI"
        client = arxiv.Client()
        search = arxiv.Search(query=query, max_results=max_results, sort_by=arxiv.SortCriterion.SubmittedDate)
        items = []
        for result in client.results(search):
            items.append(ContentItemData(
                source="arxiv", type="paper", title=result.title,
                summary=result.summary, url=result.entry_id,
                authors=[str(a) for a in result.authors],
                tags=list(result.categories),
                metadata={"published": result.published.isoformat()},
            ))
        return items

    def get_schedule(self) -> str:
        return "0 9 * * *"
