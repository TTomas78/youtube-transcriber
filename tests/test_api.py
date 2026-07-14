from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from youtube_to_text.api import app


@pytest.fixture
def client():
    return TestClient(app)


@patch("youtube_to_text.api.init_db")
@patch("youtube_to_text.api.create_job")
@patch("youtube_to_text.api.process_job")
def test_post_transcribe(mock_process_job, mock_create_job, mock_init_db, client):
    mock_job = MagicMock()
    mock_job.job_id = "job-1"
    mock_job.status = "pending"
    mock_job.url = "https://www.youtube.com/watch?v=abc123"
    mock_job.model = "base"
    mock_job.webhook_url = "https://example.com/webhook"
    mock_job.metadata = '{"race_id": "1"}'
    mock_job.created_at = "2026-07-13T21:30:00Z"
    mock_create_job.return_value = mock_job

    response = client.post(
        "/transcribe",
        json={
            "url": "https://www.youtube.com/watch?v=abc123",
            "model": "base",
            "webhook_url": "https://example.com/webhook",
            "metadata": {"race_id": "1"},
        },
    )

    assert response.status_code == 202
    data = response.json()
    assert data["job_id"] == "job-1"
    assert data["status"] == "pending"
    assert data["metadata"] == {"race_id": "1"}
    mock_create_job.assert_called_once_with(
        url="https://www.youtube.com/watch?v=abc123",
        model="base",
        webhook_url="https://example.com/webhook",
        metadata='{"race_id": "1"}',
    )
    mock_process_job.assert_called_once()


@patch("youtube_to_text.api.init_db")
@patch("youtube_to_text.api.get_job")
def test_get_job(mock_get_job, mock_init_db, client):
    mock_job = MagicMock()
    mock_job.job_id = "job-1"
    mock_job.status = "completed"
    mock_job.url = "https://www.youtube.com/watch?v=abc123"
    mock_job.model = "base"
    mock_job.webhook_url = "https://example.com/webhook"
    mock_job.metadata = '{"race_id": "1"}'
    mock_job.transcription = "hello"
    mock_job.error = None
    mock_job.created_at = "2026-07-13T21:30:00Z"
    mock_job.updated_at = "2026-07-13T21:35:00Z"
    mock_get_job.return_value = mock_job

    response = client.get("/jobs/job-1")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == "job-1"
    assert data["status"] == "completed"
    assert data["metadata"] == {"race_id": "1"}
    assert data["transcription"] == "hello"


@patch("youtube_to_text.api.init_db")
@patch("youtube_to_text.api.get_job")
def test_get_job_not_found(mock_get_job, mock_init_db, client):
    mock_get_job.return_value = None

    response = client.get("/jobs/job-1")

    assert response.status_code == 404


@patch("youtube_to_text.api.init_db")
def test_post_transcribe_invalid_url(mock_init_db, client):
    response = client.post(
        "/transcribe",
        json={
            "url": "not-a-url",
            "webhook_url": "https://example.com/webhook",
        },
    )

    assert response.status_code == 400
    assert "detail" in response.json()


@patch("youtube_to_text.api.init_db")
def test_post_transcribe_invalid_model(mock_init_db, client):
    response = client.post(
        "/transcribe",
        json={
            "url": "https://www.youtube.com/watch?v=abc123",
            "model": "gigantic",
            "webhook_url": "https://example.com/webhook",
        },
    )

    assert response.status_code == 422


@patch("youtube_to_text.api.init_db")
def test_post_transcribe_missing_webhook_url(mock_init_db, client):
    response = client.post(
        "/transcribe",
        json={
            "url": "https://www.youtube.com/watch?v=abc123",
            "model": "base",
        },
    )

    assert response.status_code == 422
