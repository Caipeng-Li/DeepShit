import pytest
from unittest.mock import patch, MagicMock
from app.providers.arxiv_provider import ArxivProvider

@pytest.mark.asyncio
async def test_arxiv_provider_fetch():
    provider = ArxivProvider()
    assert provider.name == "arxiv"
    mock_result = MagicMock()
    mock_result.title = "Attention Is All You Need"
    mock_result.summary = "We propose a new architecture..."
    mock_result.entry_id = "http://arxiv.org/abs/1706.03762"
    mock_result.authors = [MagicMock(name="Vaswani")]
    mock_result.categories = ["cs.CL"]
    mock_result.published = MagicMock()
    mock_result.published.isoformat.return_value = "2017-06-12"

    with patch("app.providers.arxiv_provider.arxiv.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.results.return_value = iter([mock_result])
        mock_client_cls.return_value = mock_client
        items = await provider.fetch({"keywords": ["transformer"]})
        assert len(items) == 1
        assert items[0].source == "arxiv"
        assert items[0].title == "Attention Is All You Need"

def test_arxiv_schedule():
    provider = ArxivProvider()
    assert provider.get_schedule() == "0 9 * * *"
