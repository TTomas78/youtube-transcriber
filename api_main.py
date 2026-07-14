"""Entry point for the YouTube to Text API server."""

import os

import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("youtube_to_text.api:app", host="0.0.0.0", port=port, reload=False)
