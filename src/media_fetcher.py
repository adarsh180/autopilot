"""HD vertical stock clip fetcher (Pexels + Pixabay) with studio editorial motion-graphic fallback."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFilter

from .config import get_env
from .scriptwriter import ScenePlan


@dataclass
class SceneMedia:
    scene_index: int
    media_path: Path
    is_video: bool
    source: str


_MOOD_PALETTES = {
    "dark_tech": ((10, 14, 28), (18, 34, 68), (0, 212, 255), (99, 102, 241)),
    "finance": ((8, 22, 20), (14, 48, 38), (16, 185, 129), (255, 184, 0)),
    "electric": ((18, 10, 32), (42, 18, 72), (168, 85, 247), (0, 229, 255)),
    "warm_insight": ((24, 14, 12), (56, 28, 18), (255, 184, 0), (249, 115, 22)),
}


def _pick_best_pexels_file(video_files: list[dict[str, Any]]) -> str | None:
    """Prefer vertical HD MP4 around 720p-1080p so downloads stay fast and razor-sharp."""
    scored: list[tuple[int, str]] = []
    for vf in video_files:
        if vf.get("file_type") != "video/mp4":
            continue
        link = vf.get("link")
        if not link:
            continue
        w = int(vf.get("width") or 0)
        h = int(vf.get("height") or 0)
        if w == 0 or h == 0:
            continue
        vertical_bonus = 1000 if h >= w else 0
        # Target ~1080px width for vertical or ~1080px height for horizontal
        target_diff = abs(min(w, h) - 1080)
        score = vertical_bonus - target_diff
        scored.append((score, link))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


def _fetch_pexels_clip(
    query: str,
    api_key: str,
    out_path: Path,
    used_ids: set[str],
) -> bool:
    headers = {"Authorization": api_key}
    params = {"query": query, "orientation": "portrait", "per_page": 10, "size": "medium"}
    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            resp = client.get("https://api.pexels.com/videos/search", headers=headers, params=params)
            resp.raise_for_status()
            videos = resp.json().get("videos", [])
            for vid in videos:
                vid_id = f"pexels:{vid.get('id')}"
                if vid_id in used_ids:
                    continue
                if int(vid.get("duration") or 0) < 3:
                    continue
                url = _pick_best_pexels_file(vid.get("video_files", []))
                if not url:
                    continue
                with client.stream("GET", url) as dl:
                    dl.raise_for_status()
                    with out_path.open("wb") as fh:
                        for chunk in dl.iter_bytes(65536):
                            fh.write(chunk)
                used_ids.add(vid_id)
                return True
    except Exception as exc:
        print(f"[media] Pexels search failed for '{query}': {exc}")
    return False


def _fetch_pixabay_clip(
    query: str,
    api_key: str,
    out_path: Path,
    used_ids: set[str],
) -> bool:
    params = {"key": api_key, "q": query, "per_page": 8, "safesearch": "true"}
    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            resp = client.get("https://pixabay.com/api/videos/", params=params)
            resp.raise_for_status()
            hits = resp.json().get("hits", [])
            for hit in hits:
                vid_id = f"pixabay:{hit.get('id')}"
                if vid_id in used_ids:
                    continue
                videos = hit.get("videos", {})
                candidate = videos.get("large") or videos.get("medium")
                url = (candidate or {}).get("url")
                if not url:
                    continue
                with client.stream("GET", url) as dl:
                    dl.raise_for_status()
                    with out_path.open("wb") as fh:
                        for chunk in dl.iter_bytes(65536):
                            fh.write(chunk)
                used_ids.add(vid_id)
                return True
    except Exception as exc:
        print(f"[media] Pixabay search failed for '{query}': {exc}")
    return False


def _generate_editorial_backdrop(scene: ScenePlan, out_path: Path, width: int = 1080, height: int = 1920) -> Path:
    """Create a rich, high-res dark-mode cinematic gradient + glowing geometric backdrop."""
    c_top, c_bot, orb_a, orb_b = _MOOD_PALETTES.get(scene.mood, _MOOD_PALETTES["dark_tech"])
    seed = int(hashlib.md5(f"{scene.index}:{scene.visual_query}".encode()).hexdigest()[:8], 16)

    # 1. Smooth vertical gradient base
    img = Image.new("RGB", (width, height), c_top)
    draw = ImageDraw.Draw(img)
    for y in range(0, height, 4):
        t = y / height
        r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
        g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
        b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
        draw.rectangle([(0, y), (width, y + 4)], fill=(r, g, b))

    # 2. Glowing ambient bokeh orbs
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    orb1_x = int(width * (0.2 + ((seed % 60) / 100.0)))
    orb1_y = int(height * (0.24 + (((seed >> 4) % 25) / 100.0)))
    orb2_x = int(width * (0.8 - ((seed % 50) / 100.0)))
    orb2_y = int(height * (0.68 + (((seed >> 8) % 20) / 100.0)))

    r1 = 420
    r2 = 480
    gdraw.ellipse((orb1_x - r1, orb1_y - r1, orb1_x + r1, orb1_y + r1), fill=(*orb_a, 95))
    gdraw.ellipse((orb2_x - r2, orb2_y - r2, orb2_x + r2, orb2_y + r2), fill=(*orb_b, 80))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=145))

    img = Image.alpha_composite(img.convert("RGBA"), glow)

    # 3. Subtle modern fintech/tech grid + geometric rings
    grid = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gr = ImageDraw.Draw(grid)
    step = 90
    for x in range(0, width, step):
        gr.line([(x, 0), (x, height)], fill=(255, 255, 255, 14), width=1)
    for y in range(0, height, step):
        gr.line([(0, y), (width, y)], fill=(255, 255, 255, 14), width=1)

    cx, cy = width // 2, int(height * 0.44)
    for rad in (220, 340, 460):
        gr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(255, 255, 255, 22), width=2)

    # Accent data pulse waveform line across mid-upper canvas
    pts = []
    phase = (seed % 100) / 15.0
    for x in range(80, width - 80, 18):
        nx = (x - 80) / (width - 160)
        envelope = math.sin(nx * math.pi)
        y = int(height * 0.44 + math.sin(nx * 10.0 + phase) * 85 * envelope + math.cos(nx * 21.0) * 28 * envelope)
        pts.append((x, y))
    if len(pts) > 2:
        gr.line(pts, fill=(*orb_a, 155), width=5)

    final_img = Image.alpha_composite(img, grid).convert("RGB")
    final_img.save(out_path, quality=95)
    return out_path


def fetch_scene_media(
    scenes: list[ScenePlan],
    out_dir: Path,
    cfg: dict[str, Any],
    demo_mode: bool = False,
) -> list[SceneMedia]:
    """Download unique vertical HD footage per scene, or craft rich editorial backdrops."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pexels_key = "" if demo_mode else get_env("PEXELS_API_KEY")
    pixabay_key = "" if demo_mode else get_env("PIXABAY_API_KEY")
    width = int(cfg["video"].get("width", 1080))
    height = int(cfg["video"].get("height", 1920))

    used_ids: set[str] = set()
    media_list: list[SceneMedia] = []

    for scene in scenes:
        mp4_path = out_dir / f"raw_scene_{scene.index:02d}.mp4"
        if pexels_key and _fetch_pexels_clip(scene.visual_query, pexels_key, mp4_path, used_ids):
            media_list.append(SceneMedia(scene.index, mp4_path, True, "pexels"))
            continue
        if pixabay_key and _fetch_pixabay_clip(scene.visual_query, pixabay_key, mp4_path, used_ids):
            media_list.append(SceneMedia(scene.index, mp4_path, True, "pixabay"))
            continue

        # Fallback: crisp editorial dark-mode visual backdrop
        png_path = out_dir / f"backdrop_scene_{scene.index:02d}.jpg"
        _generate_editorial_backdrop(scene, png_path, width=width, height=height)
        media_list.append(SceneMedia(scene.index, png_path, False, "editorial_backdrop"))

    return media_list
