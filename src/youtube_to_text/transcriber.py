"""Transcribe audio to text using OpenAI Whisper."""

from pathlib import Path

import whisper

from youtube_to_text.exceptions import TranscriptionError


def transcribe_audio(audio_path: Path, model_name: str = "tiny") -> str:
    """Transcribe `audio_path` to plain text using Whisper `model_name`.

    Returns:
        Transcribed text.

    Raises:
        TranscriptionError: If the model cannot be loaded or transcription fails.
    """
    try:
        model = whisper.load_model(model_name)
        result = model.transcribe(str(audio_path))
    except Exception as exc:
        raise TranscriptionError(f"Transcription failed: {exc}") from exc

    return result.get("text", "").strip()
