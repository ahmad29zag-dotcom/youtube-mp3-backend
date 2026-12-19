import os
import re
import tempfile
from pathlib import Path

import yt_dlp
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConvertRequest(BaseModel):
    url: str

@app.get("/")
def home():
    return {"status": "YouTube MP3 backend is running"}

@app.post("/api/convert")
def convert(data: ConvertRequest):
    url = data.url.strip()

    if not re.match(
        r"^https?://(www\.)?(youtube\.com|youtu\.be)/",
        url
    ):
        raise HTTPException(400, "Invalid YouTube URL")

    temp_dir = tempfile.mkdtemp()

    options = {
        "format": "bestaudio/best",
        "outtmpl": f"{temp_dir}/audio.%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "max_filesize": 100 * 1024 * 1024,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }

    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=False)

            if info.get("duration", 0) > 600:
                raise HTTPException(
                    400, "Videos must be 10 minutes or shorter"
                )

            downloader.download([url])

        mp3 = Path(temp_dir) / "audio.mp3"

        if not mp3.exists():
            raise Exception("MP3 conversion failed")

        title = re.sub(
            r'[\\/:*?"<>|]', "",
            info.get("title", "audio")
        )[:100]

        return FileResponse(
            str(mp3),
            media_type="audio/mpeg",
            filename=f"{title}.mp3",
            background=None,
        )

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, str(error))
      
