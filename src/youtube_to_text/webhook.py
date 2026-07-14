"""Webhook delivery with retries."""

import asyncio

import httpx


RETRY_DELAYS = [1, 5, 15]


async def call_webhook(webhook_url: str, payload: dict) -> None:
    """POST `payload` to `webhook_url`, retrying on failure."""
    async with httpx.AsyncClient() as client:
        for attempt, delay in enumerate(RETRY_DELAYS):
            try:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    timeout=30,
                )
                await response.raise_for_status()
                return
            except Exception:
                if attempt < len(RETRY_DELAYS) - 1:
                    await asyncio.sleep(delay)
