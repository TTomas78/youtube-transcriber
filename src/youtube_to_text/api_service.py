"""Business logic for processing transcription jobs."""

import json
import tempfile
from pathlib import Path
from typing import Any, Optional

from youtube_to_text.db import update_job
from youtube_to_text.downloader import download_audio
from youtube_to_text.transcriber import transcribe_audio
from youtube_to_text.webhook import call_webhook


def _build_payload(
    job_id: str,
    status: str,
    url: str,
    model: str,
    metadata: Any,
    transcription: Optional[str],
    error: Optional[str],
) -> dict:
    from datetime import datetime, timezone

    return {
        "job_id": job_id,
        "status": status,
        "url": url,
        "model": model,
        "metadata": metadata,
        "transcription": transcription,
        "error": error,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }


async def process_job(
    job_id: str,
    url: str,
    model: str,
    webhook_url: str,
    metadata: Any,
    db_path: Optional[Path] = None,
) -> None:
    """Download, transcribe, and notify webhook for a single job."""
    update_job(job_id, status="processing", db_path=db_path)

    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            audio_path = download_audio(url, Path(tmp_dir))
            transcription = transcribe_audio(audio_path, model_name=model)

        update_job(
            job_id,
            status="completed",
            transcription=transcription,
            db_path=db_path,
        )
        payload = _build_payload(
            job_id=job_id,
            status="completed",
            url=url,
            model=model,
            metadata=metadata,
            transcription=transcription,
            error=None,
        )
    except Exception as exc:
        error_msg = str(exc)
        update_job(job_id, status="failed", error=error_msg, db_path=db_path)
        payload = _build_payload(
            job_id=job_id,
            status="failed",
            url=url,
            model=model,
            metadata=metadata,
            transcription=None,
            error=error_msg,
        )

    await call_webhook(webhook_url, payload)
