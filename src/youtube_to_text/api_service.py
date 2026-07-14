"""Business logic for processing transcription jobs."""

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from youtube_to_text.db import update_job
from youtube_to_text.downloader import download_audio
from youtube_to_text.transcriber import transcribe_audio
from youtube_to_text.webhook import call_webhook


logger = logging.getLogger(__name__)


def _build_payload(
    job_id: str,
    status: str,
    url: str,
    model: str,
    metadata: Any,
    transcription: Optional[str],
    error: Optional[str],
) -> dict:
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
    status = "failed"
    transcription: Optional[str] = None
    error: Optional[str] = None

    try:
        update_job(job_id, status="processing", db_path=db_path)
        with tempfile.TemporaryDirectory() as tmp_dir:
            audio_path = download_audio(url, Path(tmp_dir))
            transcription = transcribe_audio(audio_path, model_name=model)
        update_job(
            job_id,
            status="completed",
            transcription=transcription,
            db_path=db_path,
        )
        status = "completed"
    except Exception as exc:
        error = str(exc)
        try:
            update_job(job_id, status="failed", error=error, db_path=db_path)
        except Exception:
            logger.exception(
                "Failed to persist job failure state for job %s", job_id
            )  # best-effort: still notify webhook with the original error

    payload = _build_payload(
        job_id=job_id,
        status=status,
        url=url,
        model=model,
        metadata=metadata,
        transcription=transcription,
        error=error,
    )
    await call_webhook(webhook_url, payload)
