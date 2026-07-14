"""Download audio from YouTube videos."""

import subprocess
from pathlib import Path

from yt_dlp import YoutubeDL

from youtube_to_text.exceptions import DownloadError


def _normalize_audio(audio_path: Path) -> Path:
    """Normalize loudness and convert `audio_path` to 16 kHz mono WAV.

    Whisper performs poorly on very quiet audio (e.g., distant crowd/commentary
    at racetracks). Loudness normalization makes low-volume speech detectable
    without changing the underlying content.
    """
    normalized_path = audio_path.with_name(audio_path.stem + "_normalized.wav")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(audio_path),
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(normalized_path),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        raise DownloadError(f"Failed to normalize audio: {exc.stderr}") from exc

    return normalized_path


def download_audio(url: str, output_dir: Path) -> Path:
    """Download audio from `url` into `output_dir` as a normalized WAV file.

    Returns:
        Path to the downloaded and normalized WAV file.

    Raises:
        DownloadError: If the download or normalization fails.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(output_dir / "audio.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except Exception as exc:
        raise DownloadError(f"Failed to download audio: {exc}") from exc

    expected_path = output_dir / "audio.wav"
    if not expected_path.exists():
        raise DownloadError(f"Expected audio file not found: {expected_path}")

    return _normalize_audio(expected_path)
