"""Main CLI orchestrator for the Daily US + India Social Video Automation Bot."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.config import ROOT_DIR, load_config
from src.history import PublishHistory
from src.media_fetcher import fetch_scene_media
from src.remotion_renderer import is_remotion_ready, render_with_remotion
from src.scriptwriter import generate_storyboard
from src.trends import fetch_daily_trends
from src.upload_instagram import is_instagram_configured, upload_instagram_reel
from src.upload_youtube import is_youtube_configured, upload_youtube_short
from src.video_editor import compose_final_video
from src.voiceover import generate_scene_voiceovers

IST = timezone(timedelta(hours=5, minutes=30))


def _wait_until_ist(target_hhmm: str) -> None:
    """Optionally wait until exact HH:MM IST (e.g. 18:00) before publishing."""
    hour, minute = (int(p) for p in target_hhmm.split(":"))
    now_ist = datetime.now(IST)
    target = now_ist.replace(hour=hour, minute=minute, second=0, microsecond=0)
    delta = (target - now_ist).total_seconds()
    if 0 < delta <= 5400:  # Up to 90 min early buffer
        print(f"[schedule] Ready early. Waiting {int(delta // 60)}m {int(delta % 60)}s until {target_hhmm} IST...")
        time.sleep(delta)


def run_pipeline(args: argparse.Namespace) -> Path:
    cfg = load_config()
    history = PublishHistory(ROOT_DIR / "data" / "history.json")
    now_ist = datetime.now(IST)
    run_id = now_ist.strftime("%Y%m%d_%H%M%S_IST")

    out_dir = ROOT_DIR / "output" / run_id
    work_dir = out_dir / "work"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Daily Social Video Bot ({run_id}) ===")

    # 1. Trend Discovery (US + India)
    candidates = []
    if not args.demo and not args.topic:
        print("[1/6] Fetching live US + India trends...")
        candidates = fetch_daily_trends(cfg, history)
        print(f"      Found {len(candidates)} fresh non-duplicate candidates.")
        for c in candidates[:5]:
            print(f"      - [{c.region}] {c.title} ({c.source}, score={c.score:.1f})")
    else:
        print("[1/6] Skipping live trend fetch (manual topic or --demo mode).")

    # 2. Script & Storyboard Generation
    print("[2/6] Generating high-retention editorial storyboard...")
    storyboard = generate_storyboard(
        cfg=cfg,
        candidates=candidates,
        recent_topics=history.recent_topics(),
        manual_topic=args.topic,
        demo_mode=args.demo,
    )
    meta_path = out_dir / "storyboard.json"
    meta_path.write_text(json.dumps(storyboard.to_dict(), indent=2), encoding="utf-8")
    print(f"      Title:     {storyboard.title}")
    print(f"      Framework: {storyboard.framework}")
    print(f"      Scenes:    {len(storyboard.scenes)}")

    # 3. Studio Human Voiceover (Gemini TTS / ElevenLabs / Kokoro / Edge-TTS)
    print("[3/6] Synthesizing broadcast-mastered voiceover...")
    scene_audios = generate_scene_voiceovers(storyboard.scenes, work_dir / "audio", cfg)
    total_dur = sum(a.duration for a in scene_audios)
    voice_used = ", ".join(sorted({a.provider_used for a in scene_audios}))
    print(f"      Total narration duration: {total_dur:.1f}s across {len(scene_audios)} beats (voice: {voice_used}).")

    # 4. HD Vertical Footage Fetching (Pexels / Pixabay optional layer)
    print("[4/6] Preparing unique HD vertical visuals per scene...")
    scene_media = fetch_scene_media(storyboard.scenes, work_dir / "media", cfg, demo_mode=args.demo)
    sources = ", ".join(sorted({m.source for m in scene_media}))
    print(f"      Visual sources used: {sources}")

    # 5. Pro 1080x1920 Video Composition (Remotion Spring-Physics Studio -> FFmpeg fallback)
    final_video_path = out_dir / f"short_{run_id}.mp4"
    engine_pref = cfg["video"].get("engine", "remotion")
    if engine_pref == "remotion" and is_remotion_ready(cfg):
        print("[5/6] Rendering 1080x1920 30fps via Remotion (spring animations, charts, whip-pans & SFX)...")
        video_path, thumb_path = render_with_remotion(
            storyboard=storyboard,
            scene_media=scene_media,
            scene_audios=scene_audios,
            work_dir=work_dir,
            final_video_path=final_video_path,
            cfg=cfg,
        )
    else:
        print("[5/6] Rendering 1080x1920 30fps via FFmpeg fallback...")
        video_path, thumb_path = compose_final_video(
            storyboard=storyboard,
            scene_media=scene_media,
            scene_audios=scene_audios,
            work_dir=work_dir,
            final_video_path=final_video_path,
            cfg=cfg,
        )
    size_mb = video_path.stat().st_size / (1024 * 1024)
    print(f"      Rendered:  {video_path} ({size_mb:.2f} MB)")
    print(f"      Thumbnail: {thumb_path}")

    if not args.keep_work:
        shutil.rmtree(work_dir, ignore_errors=True)

    # 6. Upload to YouTube Shorts & Instagram Reels
    yt_result = None
    ig_result = None
    if args.dry_run or args.demo:
        print("[6/6] Dry-run / demo mode — skipping social media uploads.")
    else:
        if args.wait_until_ist or cfg["schedule"].get("wait_for_exact_time", False):
            _wait_until_ist(cfg["schedule"].get("target_publish_time_ist", "18:00"))

        print("[6/6] Publishing to configured platforms...")
        if cfg["upload"].get("youtube_enabled", True) and not args.skip_youtube:
            if is_youtube_configured():
                yt_result = upload_youtube_short(video_path, storyboard, cfg)
            else:
                print("[youtube] Skipped — credentials not configured in environment.")

        if cfg["upload"].get("instagram_enabled", True) and not args.skip_instagram:
            if is_instagram_configured():
                ig_result = upload_instagram_reel(video_path, storyboard, cfg)
            else:
                print("[instagram] Skipped — credentials not configured in environment.")

        history.record(
            {
                "run_id": run_id,
                "source_topic": storyboard.source_topic,
                "video_title": storyboard.title,
                "framework": storyboard.framework,
                "duration_seconds": round(total_dur, 2),
                "youtube": yt_result,
                "instagram": ig_result,
            }
        )

    print("=== Done ===")
    return video_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Daily US + India YouTube Shorts & Instagram Reels Automation Bot"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Render a complete sample video locally using free Edge-TTS and editorial backdrops (no API keys needed).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run full trend + AI script + HD video render without uploading to YouTube/Instagram.",
    )
    parser.add_argument(
        "--topic",
        type=str,
        default=None,
        help="Override daily trend search with a specific custom topic.",
    )
    parser.add_argument("--skip-youtube", action="store_true", help="Skip YouTube upload.")
    parser.add_argument("--skip-instagram", action="store_true", help="Skip Instagram upload.")
    parser.add_argument(
        "--wait-until-ist",
        action="store_true",
        help="Wait until target_publish_time_ist (18:00 IST) before uploading if render finishes early.",
    )
    parser.add_argument(
        "--keep-work",
        action="store_true",
        help="Keep intermediate scene clips, ASS subtitles, and audio files in output/<run>/work.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    run_pipeline(parse_args())
