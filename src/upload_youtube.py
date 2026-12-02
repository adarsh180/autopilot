"""YouTube Shorts uploader using YouTube Data API v3 and OAuth2 refresh token."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .config import get_env
from .scriptwriter import VideoStoryboard

YOUTUBE_UPLOAD_SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]


def is_youtube_configured() -> bool:
    return bool(
        get_env("YOUTUBE_CLIENT_ID")
        and get_env("YOUTUBE_CLIENT_SECRET")
        and get_env("YOUTUBE_REFRESH_TOKEN")
    )


def upload_youtube_short(
    video_path: Path,
    storyboard: VideoStoryboard,
    cfg: dict[str, Any],
) -> dict[str, str]:
    """Upload a vertical video as a YouTube Short and return video ID and URL."""
    if not is_youtube_configured():
        raise RuntimeError(
            "YouTube credentials missing. Set YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, "
            "and YOUTUBE_REFRESH_TOKEN (run `python scripts/setup_youtube_auth.py`)."
        )

    creds = Credentials(
        token=None,
        refresh_token=get_env("YOUTUBE_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=get_env("YOUTUBE_CLIENT_ID"),
        client_secret=get_env("YOUTUBE_CLIENT_SECRET"),
        scopes=YOUTUBE_UPLOAD_SCOPE,
    )
    creds.refresh(Request())

    youtube = build("youtube", "v3", credentials=creds)

    title = storyboard.title.strip()
    if "#shorts" not in title.lower() and len(title) <= 90:
        title = f"{title} #Shorts"
    title = title[:100]

    hashtags_line = " ".join(storyboard.hashtags[:8])
    description = f"{storyboard.description.strip()}\n\n{hashtags_line}".strip()
    privacy = get_env("YOUTUBE_PRIVACY_STATUS", "public") or "public"
    category_id = str(cfg["upload"].get("youtube_category_id", "28"))
    synthetic_disclosure = bool(cfg["brand"].get("disclosure_synthetic_media", False))

    body: dict[str, Any] = {
        "snippet": {
            "title": title,
            "description": description[:5000],
            "tags": (storyboard.tags or ["Shorts", "TechNews", "AI"])[:15],
            "categoryId": category_id,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en-US",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": synthetic_disclosure,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=4 * 1024 * 1024,
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[youtube] Upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    url = f"https://www.youtube.com/shorts/{video_id}"
    print(f"[youtube] Uploaded successfully ({privacy}): {url}")
    return {"video_id": video_id, "url": url, "privacy": privacy}
