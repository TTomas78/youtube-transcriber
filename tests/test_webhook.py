import httpx
import pytest
from unittest.mock import AsyncMock, patch

from youtube_to_text.webhook import call_webhook


@pytest.mark.asyncio
async def test_call_webhook_success():
    with patch("youtube_to_text.webhook.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_response = AsyncMock()
        mock_response.raise_for_status = AsyncMock()
        mock_client.post.return_value = mock_response

        await call_webhook("https://example.com/webhook", {"status": "completed"})

        mock_client.post.assert_called_once_with(
            "https://example.com/webhook",
            json={"status": "completed"},
            timeout=30,
        )
        mock_response.raise_for_status.assert_awaited_once()


@pytest.mark.asyncio
async def test_call_webhook_retries_on_failure():
    with patch("youtube_to_text.webhook.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_client.post.side_effect = httpx.RequestError("connection error")

        with patch("youtube_to_text.webhook.asyncio.sleep", new_callable=AsyncMock):
            await call_webhook("https://example.com/webhook", {"status": "completed"})

        assert mock_client.post.call_count == 3
