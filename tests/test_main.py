from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from youtube_to_text.cli import run
from youtube_to_text.exceptions import DownloadError, TranscriptionError, ValidationError


@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.transcribe_audio")
@patch("youtube_to_text.cli.write_text")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_success(
    mock_validate: MagicMock,
    mock_write: MagicMock,
    mock_transcribe: MagicMock,
    mock_download: MagicMock,
    tmp_path: Path,
):
    mock_validate.return_value = True
    audio_path = tmp_path / "audio.wav"
    audio_path.write_text("dummy audio")
    mock_download.return_value = audio_path
    mock_transcribe.return_value = "transcribed text"

    output_path = tmp_path / "out.txt"
    run(
        url="https://www.youtube.com/watch?v=abc123",
        output=output_path,
        model="tiny",
    )

    mock_validate.assert_called_once_with("https://www.youtube.com/watch?v=abc123")
    mock_download.assert_called_once()
    mock_transcribe.assert_called_once_with(audio_path, model_name="tiny")
    mock_write.assert_called_once_with("transcribed text", output_path)


@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_invalid_url(mock_validate: MagicMock):
    mock_validate.side_effect = ValidationError("bad url")

    with pytest.raises(ValidationError):
        run(url="bad url", output=Path("out.txt"), model="tiny")


@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_download_error(
    mock_validate: MagicMock,
    mock_download: MagicMock,
):
    mock_validate.return_value = True
    mock_download.side_effect = DownloadError("fail")

    with pytest.raises(DownloadError):
        run(url="https://www.youtube.com/watch?v=abc123", output=Path("out.txt"), model="tiny")


@patch("youtube_to_text.cli.transcribe_audio")
@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_transcription_error(
    mock_validate: MagicMock,
    mock_download: MagicMock,
    mock_transcribe: MagicMock,
    tmp_path: Path,
):
    mock_validate.return_value = True
    audio_path = tmp_path / "audio.wav"
    audio_path.write_text("dummy audio")
    mock_download.return_value = audio_path
    mock_transcribe.side_effect = TranscriptionError("fail")

    with pytest.raises(TranscriptionError):
        run(url="https://www.youtube.com/watch?v=abc123", output=Path("out.txt"), model="tiny")
