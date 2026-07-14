"""SQLite persistence for transcription jobs."""

import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DB_PATH = Path(os.environ.get("YOUTUBE_TO_TEXT_DB_PATH", "jobs.db"))


@dataclass
class Job:
    job_id: str
    status: str
    url: str
    model: str
    webhook_url: str
    metadata: Optional[str]
    transcription: Optional[str]
    error: Optional[str]
    created_at: str
    updated_at: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the jobs table if it does not exist."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                url TEXT NOT NULL,
                model TEXT NOT NULL,
                webhook_url TEXT NOT NULL,
                metadata TEXT,
                transcription TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def create_job(
    url: str,
    model: str,
    webhook_url: str,
    metadata: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> Job:
    """Insert a new pending job and return it."""
    db_path = Path(db_path)
    job_id = str(uuid.uuid4())
    now = _now()
    job = Job(
        job_id=job_id,
        status="pending",
        url=url,
        model=model,
        webhook_url=webhook_url,
        metadata=metadata,
        transcription=None,
        error=None,
        created_at=now,
        updated_at=now,
    )

    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        conn.execute(
            """
            INSERT INTO jobs (job_id, status, url, model, webhook_url, metadata,
                              transcription, error, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job.job_id,
                job.status,
                job.url,
                job.model,
                job.webhook_url,
                job.metadata,
                job.transcription,
                job.error,
                job.created_at,
                job.updated_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return job


def get_job(job_id: str, db_path: Path = DB_PATH) -> Optional[Job]:
    """Fetch a job by id."""
    db_path = Path(db_path)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        row = conn.execute(
            "SELECT job_id, status, url, model, webhook_url, metadata, "
            "transcription, error, created_at, updated_at FROM jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    return Job(*row)


def update_job(
    job_id: str,
    *,
    db_path: Path = DB_PATH,
    **kwargs,
) -> None:
    """Update arbitrary fields of a job and bump updated_at."""
    db_path = Path(db_path)
    allowed_fields = {"status", "transcription", "error"}
    invalid_fields = set(kwargs) - allowed_fields
    if invalid_fields:
        raise ValueError(f"Invalid fields for update: {sorted(invalid_fields)}")
    fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
    if not fields:
        return

    set_clause = ", ".join(f"{key} = ?" for key in fields)
    values = list(fields.values()) + [_now(), job_id]

    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        cursor = conn.execute(
            f"UPDATE jobs SET {set_clause}, updated_at = ? WHERE job_id = ?",
            values,
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Job not found: {job_id}")
        conn.commit()
    finally:
        conn.close()
