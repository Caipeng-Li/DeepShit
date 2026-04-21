import pytest
from unittest.mock import patch, AsyncMock
from app.llm.router import LLMRouter

@pytest.mark.asyncio
async def test_llm_router_chat():
    router = LLMRouter()
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "test reply"

    with patch("app.llm.router.litellm.acompletion", return_value=mock_response) as mock_llm:
        result = await router.chat(
            model="claude-sonnet-4-20250514",
            messages=[{"role": "user", "content": "hello"}],
        )
        assert result == "test reply"
        mock_llm.assert_called_once()
