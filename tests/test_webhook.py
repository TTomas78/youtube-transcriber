import httpx
import pytest
from unittest.mock import AsyncMock, Mock, patch

from youtube_to_text.webhook import call_webhook


@pytest.mark.asyncio
async def test_call_webhook_success():
    with patch("youtube_to_text.webhook.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_response = AsyncMock()
        mock_response.raise_for_status = Mock()
        mock_client.post.return_value = mock_response

        await call_webhook("https://example.com/webhook", {"status": "completed"})

        mock_client.post.assert_called_once_with(
            "https://example.com/webhook",
            json={"status": "completed"},
            timeout=30,
        )
        mock_response.raise_for_status.assert_called_once()


@pytest.mark.asyncio
async def test_call_webhook_retries_on_failure():
    with patch("youtube_to_text.webhook.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_client.post.side_effect = httpx.RequestError("connection error")

        with pytest.raises(httpx.RequestError):
            with patch("youtube_to_text.webhook.asyncio.sleep", new_callable=AsyncMock):
                await call_webhook("https://example.com/webhook", {"status": "completed"})

        assert mock_client.post.call_count == 3


@pytest.mark.asyncio
async def test_call_webhook_raises_after_retries():
    last_error = httpx.RequestError("final failure")
    with patch("youtube_to_text.webhook.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value.__aenter__.return_value = mock_client
        mock_client.post.side_effect = [
            httpx.RequestError("first failure"),
            httpx.RequestError("second failure"),
            last_error,
        ]

        with patch("youtube_to_text.webhook.asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(httpx.RequestError) as exc_info:
                await call_webhook("https://example.com/webhook", {"status": "completed"})

            assert exc_info.value is last_error
        assert mock_client.post.call_count == 3
