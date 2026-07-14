from pathlib import Path
from unittest.mock import patch

import pytest

from youtube_to_text.api_service import process_job
from youtube_to_text.db import init_db


@pytest.fixture
def tmp_db(tmp_path: Path):
    db_path = tmp_path / "test_jobs.db"
    init_db(db_path)
    return db_path


@pytest.mark.asyncio
async def test_process_job_success(tmp_db: Path):
    with patch("youtube_to_text.api_service.download_audio") as mock_download:
        with patch("youtube_to_text.api_service.transcribe_audio") as mock_transcribe:
            with patch("youtube_to_text.api_service.update_job") as mock_update:
                with patch("youtube_to_text.api_service.call_webhook") as mock_webhook:
                    mock_download.return_value = Path("/tmp/audio.wav")
                    mock_transcribe.return_value = "transcribed text"

                    await process_job(
                        job_id="job-1",
                        url="https://www.youtube.com/watch?v=abc123",
                        model="base",
                        webhook_url="https://example.com/webhook",
                        metadata={"race_id": "1"},
                        db_path=tmp_db,
                    )

                    mock_update.assert_any_call("job-1", status="processing", db_path=tmp_db)
                    mock_update.assert_any_call(
                        "job-1",
                        status="completed",
                        transcription="transcribed text",
                        db_path=tmp_db,
                    )
                    mock_webhook.assert_awaited_once()
                    payload = mock_webhook.call_args[0][1]
                    assert payload["status"] == "completed"
                    assert payload["transcription"] == "transcribed text"
                    assert payload["metadata"] == {"race_id": "1"}


@pytest.mark.asyncio
async def test_process_job_failure(tmp_db: Path):
    with patch("youtube_to_text.api_service.download_audio") as mock_download:
        with patch("youtube_to_text.api_service.update_job") as mock_update:
            with patch("youtube_to_text.api_service.call_webhook") as mock_webhook:
                mock_download.side_effect = Exception("download failed")

                await process_job(
                    job_id="job-1",
                    url="https://www.youtube.com/watch?v=abc123",
                    model="base",
                    webhook_url="https://example.com/webhook",
                    metadata=None,
                    db_path=tmp_db,
                )

                mock_update.assert_any_call("job-1", status="processing", db_path=tmp_db)
                mock_update.assert_any_call(
                    "job-1",
                    status="failed",
                    error="download failed",
                    db_path=tmp_db,
                )
                mock_webhook.assert_awaited_once()
                payload = mock_webhook.call_args[0][1]
                assert payload["status"] == "failed"
                assert payload["error"] == "download failed"
                assert payload["transcription"] is None


@pytest.mark.asyncio
async def test_process_job_persist_failure(tmp_db: Path):
    with patch("youtube_to_text.api_service.update_job") as mock_update:
        with patch("youtube_to_text.api_service.call_webhook") as mock_webhook:
            mock_update.side_effect = Exception("database locked")

            await process_job(
                job_id="job-1",
                url="https://www.youtube.com/watch?v=abc123",
                model="base",
                webhook_url="https://example.com/webhook",
                metadata=None,
                db_path=tmp_db,
            )

            mock_webhook.assert_awaited_once()
            payload = mock_webhook.call_args[0][1]
            assert payload["status"] == "failed"
            assert "database locked" in payload["error"]
