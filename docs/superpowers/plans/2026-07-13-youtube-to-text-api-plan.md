# API Webhook para YouTube to Text — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agregar una API HTTP asíncrona con webhooks sobre la lógica existente de YouTube to Text, persistiendo jobs en SQLite.

**Architecture:** FastAPI expone dos endpoints (`POST /transcribe`, `GET /jobs/{job_id}`). Al crear un job se guarda en SQLite y se encola un `BackgroundTasks` que ejecuta la lógica existente (`validate → download → normalize → transcribe`). Al finalizar se notifica vía `POST` al `webhook_url` con reintentos.

**Tech Stack:** Python 3.9+, FastAPI, Uvicorn, SQLite, `httpx`, Pydantic, pytest, unittest.mock.

---

## File Structure

```
youtube-to-text/
├── api_main.py                          # entry point: uvicorn
├── requirements.txt                     # add fastapi, uvicorn, httpx
├── pyproject.toml                       # add dependencies
├── README.md                            # document API usage
└── src/youtube_to_text/
    ├── api.py                           # FastAPI app y routes
    ├── api_service.py                   # process_job: orquesta descarga/transcripción/webhook
    ├── db.py                            # SQLite init + CRUD de jobs
    ├── webhook.py                       # call_webhook con reintentos
    ├── cli.py                           # existente
    ├── downloader.py                    # existente
    ├── transcriber.py                   # existente
    ├── validator.py                     # existente
    └── writer.py                        # existente
└── tests/
    ├── test_db.py
    ├── test_webhook.py
    ├── test_api_service.py
    └── test_api.py
```

---

## Task 1: Agregar dependencias

**Files:**
- Modify: `requirements.txt`
- Modify: `pyproject.toml`

- [ ] **Step 1: Actualizar `requirements.txt`**

```text
yt-dlp>=2024.1.1
openai-whisper>=20231117
fastapi>=0.110.0
uvicorn>=0.29.0
httpx>=0.27.0
```

- [ ] **Step 2: Actualizar `pyproject.toml`**

```toml
[project]
name = "youtube-to-text"
version = "0.1.0"
description = "CLI tool to transcribe YouTube videos to plain text using local Whisper models"
requires-python = ">=3.9"
dependencies = [
    "yt-dlp>=2024.1.1",
    "openai-whisper>=20231117",
    "fastapi>=0.110.0",
    "uvicorn>=0.29.0",
    "httpx>=0.27.0",
]
```

- [ ] **Step 3: Instalar dependencias y correr tests existentes**

```bash
source .venv/Scripts/activate
pip install -r requirements.txt
pip install -e .
python -m pytest tests/ -v
```

Expected: 21 passed.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt pyproject.toml
git commit -m "chore: add fastapi, uvicorn and httpx dependencies"
```

---

## Task 2: Capa de base de datos SQLite

**Files:**
- Create: `src/youtube_to_text/db.py`
- Test: `tests/test_db.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_db.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_db.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'youtube_to_text.db'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/db.py`:

```python
"""SQLite persistence for transcription jobs."""

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("jobs.db")


@dataclass
class Job:
    job_id: str
    status: str
    url: str
    model: str
    webhook_url: str
    metadata: str | None
    transcription: str | None
    error: str | None
    created_at: str
    updated_at: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the jobs table if it does not exist."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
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
    metadata: str | None = None,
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

    conn = sqlite3.connect(str(db_path))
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


def get_job(job_id: str, db_path: Path = DB_PATH) -> Job | None:
    """Fetch a job by id."""
    db_path = Path(db_path)
    conn = sqlite3.connect(str(db_path))
    try:
        row = conn.execute(
            "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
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
    fields = {k: v for k, v in kwargs.items() if k in allowed_fields}
    if not fields:
        return

    set_clause = ", ".join(f"{key} = ?" for key in fields)
    values = list(fields.values()) + [_now(), job_id]

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            f"UPDATE jobs SET {set_clause}, updated_at = ? WHERE job_id = ?",
            values,
        )
        conn.commit()
    finally:
        conn.close()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_db.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/db.py tests/test_db.py
git commit -m "feat: add SQLite job persistence"
```

---

## Task 3: Webhook caller con reintentos

**Files:**
- Create: `src/youtube_to_text/webhook.py`
- Test: `tests/test_webhook.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_webhook.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_webhook.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'youtube_to_text.webhook'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/webhook.py`:

```python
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
                response.raise_for_status()
                return
            except Exception:
                if attempt < len(RETRY_DELAYS) - 1:
                    await asyncio.sleep(delay)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_webhook.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/webhook.py tests/test_webhook.py
git commit -m "feat: add async webhook caller with retries"
```

---

## Task 4: Servicio de procesamiento de jobs

**Files:**
- Create: `src/youtube_to_text/api_service.py`
- Test: `tests/test_api_service.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_api_service.py`:

```python
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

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
    with (
        patch("youtube_to_text.api_service.download_audio") as mock_download,
        patch("youtube_to_text.api_service.transcribe_audio") as mock_transcribe,
        patch("youtube_to_text.api_service.update_job") as mock_update,
        patch("youtube_to_text.api_service.call_webhook") as mock_webhook,
    ):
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
    with (
        patch("youtube_to_text.api_service.download_audio") as mock_download,
        patch("youtube_to_text.api_service.update_job") as mock_update,
        patch("youtube_to_text.api_service.call_webhook") as mock_webhook,
    ):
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_api_service.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'youtube_to_text.api_service'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/api_service.py`:

```python
"""Business logic for processing transcription jobs."""

import json
import tempfile
from pathlib import Path
from typing import Any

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
    transcription: str | None,
    error: str | None,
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
    db_path: Path | None = None,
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_api_service.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/api_service.py tests/test_api_service.py
git commit -m "feat: add transcription job processing service"
```

---

## Task 5: FastAPI application y endpoints

**Files:**
- Create: `src/youtube_to_text/api.py`
- Test: `tests/test_api.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_api.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_api.py -v
```

Expected: FAIL with import error.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/api.py`:

```python
"""FastAPI application for the YouTube to Text API."""

import json
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, HttpUrl

from youtube_to_text.api_service import process_job
from youtube_to_text.db import create_job, get_job, init_db
from youtube_to_text.exceptions import ValidationError
from youtube_to_text.validator import validate_youtube_url

app = FastAPI(title="YouTube to Text API")


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc: ValidationError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


class TranscribeRequest(BaseModel):
    url: str = Field(..., description="YouTube video URL")
    model: str = Field(default="tiny", description="Whisper model to use")
    webhook_url: HttpUrl = Field(..., description="URL to call when the job finishes")
    metadata: Any = Field(default=None, description="Opaque metadata echoed back in the webhook")


class TranscribeResponse(BaseModel):
    job_id: str
    status: str
    url: str
    model: str
    webhook_url: str
    metadata: Any
    created_at: str
    message: str


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.post("/transcribe", status_code=202, response_model=TranscribeResponse)
async def transcribe(
    request: TranscribeRequest,
    background_tasks: BackgroundTasks,
) -> TranscribeResponse:
    validate_youtube_url(request.url)

    metadata_json = json.dumps(request.metadata) if request.metadata is not None else None
    job = create_job(
        url=request.url,
        model=request.model,
        webhook_url=str(request.webhook_url),
        metadata=metadata_json,
    )

    background_tasks.add_task(
        process_job,
        job_id=job.job_id,
        url=job.url,
        model=job.model,
        webhook_url=job.webhook_url,
        metadata=request.metadata,
    )

    return TranscribeResponse(
        job_id=job.job_id,
        status=job.status,
        url=job.url,
        model=job.model,
        webhook_url=job.webhook_url,
        metadata=request.metadata,
        created_at=job.created_at,
        message="Transcription job accepted",
    )


@app.get("/jobs/{job_id}")
async def read_job(job_id: str) -> dict:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "job_id": job.job_id,
        "status": job.status,
        "url": job.url,
        "model": job.model,
        "webhook_url": job.webhook_url,
        "metadata": json.loads(job.metadata) if job.metadata else None,
        "transcription": job.transcription,
        "error": job.error,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_api.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/api.py tests/test_api.py
git commit -m "feat: add FastAPI endpoints for transcription jobs"
```

---

## Task 6: Entry point para Uvicorn

**Files:**
- Create: `api_main.py`

- [ ] **Step 1: Write the file**

Create `api_main.py`:

```python
"""Entry point for the YouTube to Text API server."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("youtube_to_text.api:app", host="0.0.0.0", port=8000, reload=False)
```

- [ ] **Step 2: Verificar que levanta**

```bash
source .venv/Scripts/activate
python api_main.py
```

Expected: Server starts on `http://0.0.0.0:8000`. Press Ctrl+C to stop.

- [ ] **Step 3: Commit**

```bash
git add api_main.py
git commit -m "feat: add uvicorn entry point for API"
```

---

## Task 7: Actualizar README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Agregar sección de API al final de README.md**

```markdown
## API (webhook)

También podés correr la herramienta como una API HTTP que notifica por webhook cuando termina.

### Levantar el servidor

```bash
python api_main.py
```

Por defecto corre en `http://localhost:8000`.

### Crear un job

```bash
curl -X POST "http://localhost:8000/transcribe" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "model": "large",
    "webhook_url": "https://tuservidor.com/webhook",
    "metadata": { "race_id": "123" }
  }'
```

Respuesta:

```json
{
  "job_id": "...",
  "status": "pending",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "webhook_url": "https://tuservidor.com/webhook",
  "metadata": { "race_id": "123" },
  "created_at": "2026-07-13T21:30:00Z",
  "message": "Transcription job accepted"
}
```

### Consultar estado

```bash
curl "http://localhost:8000/jobs/JOB_ID"
```

### Webhook payload

Cuando termina, se hace `POST` a `webhook_url`:

```json
{
  "job_id": "...",
  "status": "completed",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "model": "large",
  "metadata": { "race_id": "123" },
  "transcription": "texto transcrito...",
  "error": null,
  "completed_at": "2026-07-13T21:35:00Z"
}
```

En caso de error, `status` será `"failed"`, `transcription` será `null` y `error` tendrá el mensaje.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add API usage guide"
```

---

## Task 8: Full test suite y smoke test

**Files:**
- All existing and new tests.

- [ ] **Step 1: Run full test suite**

```bash
source .venv/Scripts/activate
python -m pytest tests/ -v
```

Expected: 33 tests PASS (21 originales + 2 webhook + 4 db + 2 service + 4 api).

- [ ] **Step 2: Smoke test end-to-end**

Levantar el servidor en una terminal:

```bash
python api_main.py
```

En otra terminal, crear un job:

```bash
curl -X POST "http://localhost:8000/transcribe" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=3bRR_af9KBw", "model": "base", "webhook_url": "https://webhook.site/tu-url"}'
```

Expected: devuelve `job_id` y estado `pending`. El webhook se llama cuando termina.

- [ ] **Step 3: Commit final**

```bash
git add .
git commit -m "feat: complete async API with webhook notifications"
```

---

## Self-review

### 1. Spec coverage

| Spec requirement | Task |
|---|---|
| FastAPI + SQLite + BackgroundTasks | Tasks 2, 4, 5 |
| `POST /transcribe` con `url`, `model`, `webhook_url`, `metadata` | Task 5 |
| `GET /jobs/{job_id}` | Task 5 |
| Webhook payload con `metadata` echo | Tasks 3, 4 |
| Estados `pending/processing/completed/failed` | Tasks 2, 4 |
| Reintentos del webhook | Task 3 |
| Manejo de errores | Tasks 4, 5 |
| Entry point `api_main.py` | Task 6 |
| Documentación | Task 7 |

### 2. Placeholder scan

- No `TBD`, `TODO`, or "implement later".
- All code blocks are complete.
- All test commands include expected output.

### 3. Type consistency

- `process_job` signature matches its usage in `api.py` and tests.
- `Job` dataclass fields match SQLite schema and API response.
- `metadata` flows as Python object in service/webhook and JSON string in DB.

No inconsistencies found.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-07-13-youtube-to-text-api-plan.md`. Two execution options:

1. **Subagent-Driven (recommended)** - Dispatch a fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** - Execute tasks in this session using `executing-plans`, batch execution with checkpoints.

Choose an option to proceed.
