from pathlib import Path

import pytest

from youtube_to_text.db import create_job, get_job, init_db, update_job


@pytest.fixture
def tmp_db(tmp_path: Path):
    db_path = tmp_path / "test_jobs.db"
    init_db(db_path)
    return db_path


def test_create_job(tmp_db: Path):
    job = create_job(
        url="https://www.youtube.com/watch?v=abc123",
        model="base",
        webhook_url="https://example.com/webhook",
        metadata='{"race_id": "1"}',
        db_path=tmp_db,
    )

    assert job.status == "pending"
    assert job.url == "https://www.youtube.com/watch?v=abc123"
    assert job.model == "base"
    assert job.webhook_url == "https://example.com/webhook"
    assert job.metadata == '{"race_id": "1"}'
    assert job.transcription is None
    assert job.error is None


def test_get_job(tmp_db: Path):
    job = create_job(
        url="https://www.youtube.com/watch?v=abc123",
        model="tiny",
        webhook_url="https://example.com/webhook",
        db_path=tmp_db,
    )

    fetched = get_job(job.job_id, db_path=tmp_db)

    assert fetched is not None
    assert fetched.job_id == job.job_id


def test_get_job_not_found(tmp_db: Path):
    assert get_job("non-existent", db_path=tmp_db) is None


def test_update_job(tmp_db: Path):
    job = create_job(
        url="https://www.youtube.com/watch?v=abc123",
        model="tiny",
        webhook_url="https://example.com/webhook",
        db_path=tmp_db,
    )

    update_job(job.job_id, status="completed", transcription="hello", db_path=tmp_db)

    fetched = get_job(job.job_id, db_path=tmp_db)
    assert fetched.status == "completed"
    assert fetched.transcription == "hello"


def test_update_job_not_found(tmp_db: Path):
    with pytest.raises(LookupError, match="Job not found: non-existent"):
        update_job("non-existent", status="completed", db_path=tmp_db)


def test_update_job_invalid_fields(tmp_db: Path):
    job = create_job(
        url="https://www.youtube.com/watch?v=abc123",
        model="tiny",
        webhook_url="https://example.com/webhook",
        db_path=tmp_db,
    )

    with pytest.raises(ValueError):
        update_job(job.job_id, invalid_field="value", db_path=tmp_db)
