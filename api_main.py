"""Entry point for the YouTube to Text API server."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("youtube_to_text.api:app", host="0.0.0.0", port=8000, reload=False)
