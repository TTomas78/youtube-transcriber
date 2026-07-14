"""FastAPI application for the YouTube to Text API."""

import json
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Literal, Optional, Union

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, HttpUrl

from youtube_to_text.api_service import process_job
from youtube_to_text.db import create_job, get_job, init_db
from youtube_to_text.exceptions import ValidationError
from youtube_to_text.validator import validate_youtube_url


MetadataType = Union[Dict[str, Any], List[Any], str, int, float, bool, None]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="YouTube to Text API", lifespan=lifespan)


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc: ValidationError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


class TranscribeRequest(BaseModel):
    url: str = Field(..., description="YouTube video URL")
    model: Literal["tiny", "base", "small", "medium", "large"] = Field(default="tiny", description="Whisper model to use")
    webhook_url: HttpUrl = Field(..., description="URL to call when the job finishes")
    metadata: MetadataType = Field(default=None, description="Opaque metadata echoed back in the webhook")


class TranscribeResponse(BaseModel):
    job_id: str
    status: str
    url: str
    model: str
    webhook_url: str
    metadata: MetadataType
    created_at: str
    message: str


class JobResponse(BaseModel):
    job_id: str
    status: str
    url: str
    model: str
    webhook_url: str
    metadata: MetadataType
    transcription: Optional[str]
    error: Optional[str]
    created_at: str
    updated_at: str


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


@app.get("/jobs/{job_id}", response_model=JobResponse)
async def read_job(job_id: str) -> JobResponse:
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
