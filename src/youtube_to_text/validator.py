"""URL validation for YouTube links."""

from urllib.parse import urlparse

from youtube_to_text.exceptions import ValidationError


ALLOWED_NETLOCKS = {
    "www.youtube.com",
    "youtube.com",
    "youtu.be",
    "music.youtube.com",
}


def validate_youtube_url(url: str) -> bool:
    """Validate that `url` is a valid YouTube video URL.

    Raises:
        ValidationError: If the URL is not a valid YouTube video URL.

    Returns:
        True if the URL is valid.
    """
    if not url or not isinstance(url, str):
        raise ValidationError("URL must be a non-empty string")

    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise ValidationError(f"Malformed URL: {exc}") from exc

    if parsed.netloc not in ALLOWED_NETLOCKS:
        raise ValidationError(f"Not a YouTube URL: {parsed.netloc}")

    if parsed.netloc == "youtu.be":
        path = parsed.path.strip("/")
        if not path:
            raise ValidationError("Short YouTube URL is missing video ID")
    else:
        query = parsed.query
        if "v=" not in query:
            raise ValidationError("YouTube URL is missing video ID (?v=...)")

    return True
