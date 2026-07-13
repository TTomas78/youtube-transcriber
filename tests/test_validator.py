import pytest

from youtube_to_text.exceptions import ValidationError
from youtube_to_text.validator import validate_youtube_url


def test_accepts_standard_youtube_watch_url():
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_accepts_youtu_be_short_url():
    url = "https://youtu.be/dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_accepts_youtube_music_url():
    url = "https://music.youtube.com/watch?v=dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_rejects_non_youtube_url():
    with pytest.raises(ValidationError):
        validate_youtube_url("https://vimeo.com/123456")


def test_rejects_empty_string():
    with pytest.raises(ValidationError):
        validate_youtube_url("")


def test_rejects_malformed_url():
    with pytest.raises(ValidationError):
        validate_youtube_url("not a url")


def test_rejects_url_without_video_id():
    with pytest.raises(ValidationError):
        validate_youtube_url("https://www.youtube.com/watch")
