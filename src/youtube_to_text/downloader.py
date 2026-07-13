"""Download audio from YouTube videos."""

from pathlib import Path

from yt_dlp import YoutubeDL

from youtube_to_text.exceptions import DownloadError


def download_audio(url: str, output_dir: Path) -> Path:
    """Download audio from `url` into `output_dir` as a WAV file.

    Returns:
        Path to the downloaded WAV file.

    Raises:
        DownloadError: If the download fails.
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

    return expected_path
