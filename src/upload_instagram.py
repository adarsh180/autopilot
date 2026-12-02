"""Instagram Reels uploader using Meta Graph API + free GitHub Releases temporary video hosting."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import httpx

from .config import get_env
from .scriptwriter import VideoStoryboard

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def is_instagram_configured() -> bool:
    return bool(get_env("IG_USER_ID") and get_env("IG_ACCESS_TOKEN"))


def _upload_to_github_release(video_path: Path, tag_name: str) -> tuple[str, int | None]:
    """Host MP4 briefly as a GitHub Release asset (₹0) so Meta Graph API can fetch it via HTTPS."""
    repo = get_env("GITHUB_REPO")
    token = get_env("GITHUB_TOKEN")
    if not repo or not token:
        raise RuntimeError(
            "Instagram Reels API requires a public HTTPS video URL. "
            "Set GITHUB_REPO + GITHUB_TOKEN (automatic in GitHub Actions) or PUBLIC_MEDIA_BASE_URL."
        )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        # 1. Create lightweight release
        rel_resp = client.post(
            f"https://api.github.com/repos/{repo}/releases",
            headers=headers,
            json={
                "tag_name": tag_name,
                "name": f"Reel Staging {tag_name}",
                "body": "Temporary public staging asset for Instagram Reels Graph API.",
                "draft": False,
                "prerelease": True,
            },
        )
        rel_resp.raise_for_status()
        release = rel_resp.json()
        release_id = release["id"]
        upload_url = release["upload_url"].split("{")[0]

        # 2. Upload MP4 binary
        asset_headers = {**headers, "Content-Type": "video/mp4"}
        with video_path.open("rb") as fh:
            up_resp = client.post(
                f"{upload_url}?name={video_path.name}",
                headers=asset_headers,
                content=fh.read(),
            )
        up_resp.raise_for_status()
        download_url = up_resp.json()["browser_download_url"]
        return download_url, release_id


def _delete_github_release(release_id: int | None, tag_name: str) -> None:
    repo = get_env("GITHUB_REPO")
    token = get_env("GITHUB_TOKEN")
    if not repo or not token or not release_id:
        return
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    try:
        with httpx.Client(timeout=20.0) as client:
            client.delete(f"https://api.github.com/repos/{repo}/releases/{release_id}", headers=headers)
            client.delete(f"https://api.github.com/repos/{repo}/git/refs/tags/{tag_name}", headers=headers)
    except Exception as exc:
        print(f"[instagram] Warning: temporary GitHub staging cleanup skipped: {exc}")


def upload_instagram_reel(
    video_path: Path,
    storyboard: VideoStoryboard,
    cfg: dict[str, Any],
) -> dict[str, str]:
    """Upload and publish a vertical MP4 as an Instagram Reel via Meta Graph API."""
    if not is_instagram_configured():
        raise RuntimeError(
            "Instagram credentials missing. Set IG_USER_ID and IG_ACCESS_TOKEN "
            "(requires a free Instagram Business or Creator account linked to a Facebook Page)."
        )

    ig_user_id = get_env("IG_USER_ID")
    access_token = get_env("IG_ACCESS_TOKEN")
    public_base = get_env("PUBLIC_MEDIA_BASE_URL")

    tag_name = f"reel-staging-{int(time.time())}"
    release_id: int | None = None

    if public_base:
        video_url = f"{public_base.rstrip('/')}/{video_path.name}"
    else:
        print("[instagram] Staging MP4 on GitHub Releases for Meta Graph API fetch...")
        video_url, release_id = _upload_to_github_release(video_path, tag_name)

    caption = (storyboard.instagram_caption or storyboard.description).strip()[:2200]

    try:
        with httpx.Client(timeout=60.0) as client:
            # 1. Create Reels media container
            create_resp = client.post(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                data={
                    "media_type": "REELS",
                    "video_url": video_url,
                    "caption": caption,
                    "share_to_feed": "true",
                    "access_token": access_token,
                },
            )
            create_resp.raise_for_status()
            creation_id = create_resp.json()["id"]
            print(f"[instagram] Container created ({creation_id}), waiting for Meta processing...")

            # 2. Poll container status until FINISHED
            for _ in range(30):
                time.sleep(6)
                status_resp = client.get(
                    f"{GRAPH_BASE}/{creation_id}",
                    params={"fields": "status_code,status", "access_token": access_token},
                )
                status_resp.raise_for_status()
                st = status_resp.json()
                code = st.get("status_code")
                if code == "FINISHED":
                    break
                if code in ("ERROR", "EXPIRED"):
                    raise RuntimeError(f"Instagram container processing failed: {st}")
            else:
                raise RuntimeError("Timed out waiting for Instagram container to finish processing.")

            # 3. Publish Reel
            pub_resp = client.post(
                f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                data={"creation_id": creation_id, "access_token": access_token},
            )
            pub_resp.raise_for_status()
            media_id = pub_resp.json()["id"]
            print(f"[instagram] Reel published successfully! Media ID: {media_id}")
            return {"media_id": media_id, "creation_id": creation_id}
    finally:
        if release_id:
            _delete_github_release(release_id, tag_name)
