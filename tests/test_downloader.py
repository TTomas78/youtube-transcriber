from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from youtube_to_text.downloader import download_audio
from youtube_to_text.exceptions import DownloadError


@patch("youtube_to_text.downloader._normalize_audio")
@patch("youtube_to_text.downloader.YoutubeDL")
def test_download_audio_success(
    mock_ytdl_class: MagicMock,
    mock_normalize: MagicMock,
    tmp_path: Path,
):
    mock_ytdl = MagicMock()
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

    # Simulate yt-dlp creating the output file.
    expected_path = tmp_path / "audio.wav"
    expected_path.write_text("dummy wav")
    mock_normalize.return_value = expected_path

    output_path = download_audio("https://www.youtube.com/watch?v=abc123", tmp_path)

    assert output_path == expected_path
    mock_ytdl.download.assert_called_once_with(["https://www.youtube.com/watch?v=abc123"])
    mock_normalize.assert_called_once_with(expected_path)


@patch("youtube_to_text.downloader.YoutubeDL")
def test_download_audio_raises_on_failure(mock_ytdl_class: MagicMock, tmp_path: Path):
    mock_ytdl = MagicMock()
    mock_ytdl.download.side_effect = Exception("network error")
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

    with pytest.raises(DownloadError):
        download_audio("https://www.youtube.com/watch?v=abc123", tmp_path)


@patch("youtube_to_text.downloader._normalize_audio")
@patch("youtube_to_text.downloader.YoutubeDL")
def test_download_audio_raises_on_normalization_failure(
    mock_ytdl_class: MagicMock,
    mock_normalize: MagicMock,
    tmp_path: Path,
):
    mock_ytdl = MagicMock()
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

    expected_path = tmp_path / "audio.wav"
    expected_path.write_text("dummy wav")
    mock_normalize.side_effect = DownloadError("ffmpeg failed")

    with pytest.raises(DownloadError):
        download_audio("https://www.youtube.com/watch?v=abc123", tmp_path)
