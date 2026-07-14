"""Webhook delivery with retries."""

import asyncio
import logging
from typing import Any, Dict, Optional

import httpx


logger = logging.getLogger(__name__)
RETRY_DELAYS = [1, 5, 15]


async def call_webhook(webhook_url: str, payload: Dict[str, Any]) -> None:
    """POST `payload` to `webhook_url`, retrying on httpx errors."""
    last_error: Optional[httpx.HTTPError] = None
    async with httpx.AsyncClient() as client:
        for attempt, delay in enumerate(RETRY_DELAYS):
            try:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    timeout=30,
                )
                response.raise_for_status()
                return
            except httpx.HTTPError as exc:
                last_error = exc
                logger.warning(
                    "Webhook attempt %d failed for %s: %s",
                    attempt + 1,
                    webhook_url,
                    exc,
                )
                if attempt < len(RETRY_DELAYS) - 1:
                    await asyncio.sleep(delay)

    if last_error is not None:
        raise last_error
