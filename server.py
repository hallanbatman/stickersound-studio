import os
import uuid
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import yt_dlp

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


class MediaRequest(BaseModel):
    url: str


@app.post("/fetch")
def fetch_media(req: MediaRequest, request: Request):
    """Downloads a video from YouTube, TikTok, Instagram, or X using yt-dlp."""
    file_id = str(uuid.uuid4())
    output_template = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")

    ydl_opts = {
        "format": "best[ext=mp4][height<=720]/best[ext=mp4]/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "web"],
            }
        },
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(req.url, download=True)
            filename = ydl.prepare_filename(info)

        if not os.path.exists(filename):
            raise HTTPException(status_code=500, detail="File failed to save.")
        base_url = str(request.base_url).rstrip("/")
        return {
            "status": "ok",
            "title": info.get("title", "Downloaded Media"),
            "duration": info.get("duration", 0),
            "video_url": f"{base_url}/media/{os.path.basename(filename)}",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/media/{filename}")
def serve_media(filename: str):
    """Serves the downloaded video file back to StickerSound Studio."""
    file_path = os.path.join(DOWNLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Media file not found.")
    return FileResponse(file_path, media_type="video/mp4")
