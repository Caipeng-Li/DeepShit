import pytest

from app.providers import arxiv_provider
from app.providers.arxiv_provider import ArxivProvider


@pytest.mark.asyncio
async def test_arxiv_provider_quotes_multi_word_keywords(monkeypatch):
    captured = {}

    class FakeClient:
        def results(self, _search):
            return []

    class FakeSearch:
        def __init__(self, *, query, max_results, sort_by):
            captured["query"] = query
            captured["max_results"] = max_results
            captured["sort_by"] = sort_by

    monkeypatch.setattr(arxiv_provider.arxiv, "Client", FakeClient)
    monkeypatch.setattr(arxiv_provider.arxiv, "Search", FakeSearch)

    await ArxivProvider().fetch({"keywords": ["LLM", "deep research"], "max_results": 3})

    assert 'abs:"deep research"' in captured["query"]
    assert "abs:LLM" in captured["query"]
    assert captured["max_results"] == 3
