"""Remotion (React + Spring Physics) motion-graphics video renderer bridge."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .ffmpeg_utils import run_ffmpeg
from .media_fetcher import SceneMedia
from .scriptwriter import VideoStoryboard
from .sfx import prepare_all_audio_assets
from .voiceover import SceneAudio


def is_remotion_ready(cfg: dict[str, Any]) -> bool:
    studio_dir = Path(cfg["_root_dir"]) / "remotion-studio"
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    return bool(npx and (studio_dir / "node_modules" / "remotion").exists())


def render_with_remotion(
    storyboard: VideoStoryboard,
    scene_media: list[SceneMedia],
    scene_audios: list[SceneAudio],
    work_dir: Path,
    final_video_path: Path,
    cfg: dict[str, Any],
) -> tuple[Path, Path]:
    """Stage scene assets into remotion-studio/public/run/, render via Remotion CLI, and export thumbnail."""
    root = Path(cfg["_root_dir"])
    studio_dir = root / "remotion-studio"
    public_run_dir = studio_dir / "public" / "run"

    if public_run_dir.exists():
        shutil.rmtree(public_run_dir, ignore_errors=True)
    public_run_dir.mkdir(parents=True, exist_ok=True)

    vcfg = cfg["video"]
    fps = int(vcfg.get("fps", 30))
    total_sec = sum(a.duration for a in scene_audios)

    # 1. Generate studio SFX (whoosh, pop, hook hit) + pulsing rhythmic BGM beat
    audio_assets = prepare_all_audio_assets(total_sec + 0.5, work_dir / "sfx", cfg)
    staged_bgm = public_run_dir / "bgm.m4a"
    staged_whoosh = public_run_dir / "sfx_whoosh.wav"
    staged_pop = public_run_dir / "sfx_pop.wav"
    staged_hit = public_run_dir / "sfx_hit.wav"
    shutil.copy2(audio_assets["bgm"], staged_bgm)
    shutil.copy2(audio_assets["whoosh"], staged_whoosh)
    shutil.copy2(audio_assets["pop"], staged_pop)
    shutil.copy2(audio_assets["hit"], staged_hit)

    media_by_idx = {m.scene_index: m for m in scene_media}
    audio_by_idx = {a.scene_index: a for a in scene_audios}

    # 2. Build frame-accurate Remotion props
    scene_props: list[dict[str, Any]] = []
    frame_cursor = 0
    for scene in storyboard.scenes:
        sa = audio_by_idx[scene.index]
        sm = media_by_idx.get(scene.index)
        dur_frames = max(24, int(math.ceil(sa.duration * fps)))

        audio_rel = f"run/audio_{scene.index:02d}{sa.audio_path.suffix}"
        shutil.copy2(sa.audio_path, studio_dir / "public" / audio_rel)

        broll_rel = None
        if sm and sm.is_video and sm.media_path.exists():
            broll_rel = f"run/broll_{scene.index:02d}.mp4"
            shutil.copy2(sm.media_path, studio_dir / "public" / broll_rel)

        scene_props.append(
            {
                "index": scene.index,
                "startFrame": frame_cursor,
                "durationInFrames": dur_frames,
                "layout": scene.layout,
                "narration": scene.narration,
                "badgeLabel": scene.badge_label,
                "badgeValue": scene.badge_value,
                "mood": scene.mood,
                "statNumber": scene.stat_number,
                "statPrefix": scene.stat_prefix,
                "statSuffix": scene.stat_suffix,
                "chartBars": scene.chart_bars,
                "leftLabel": scene.left_label,
                "leftValue": scene.left_value,
                "rightLabel": scene.right_label,
                "rightValue": scene.right_value,
                "workflowSteps": scene.workflow_steps,
                "globeFrom": scene.globe_from,
                "globeTo": scene.globe_to,
                "dsaItems": scene.dsa_items,
                "dsaTargetIndex": scene.dsa_target_index,
                "formulaText": scene.formula_text,
                "brollFile": broll_rel,
                "audioFile": audio_rel,
                "words": [
                    {"text": w.text, "startSec": round(w.start, 3), "endSec": round(w.end, 3)}
                    for w in sa.words
                ],
            }
        )
        frame_cursor += dur_frames

    props_payload = {
        "brandHandle": cfg["brand"].get("handle", "@PaperAndSilicon"),
        "brandName": cfg["brand"].get("name", "Paper & Silicon"),
        "title": storyboard.title,
        "accentColor": vcfg.get("accent_color_hex", "#FFB800"),
        "secondaryColor": vcfg.get("secondary_color_hex", "#00E5FF"),
        "fps": fps,
        "totalDurationInFrames": frame_cursor,
        "bgmFile": "run/bgm.m4a",
        "bgmVolume": float(vcfg.get("background_music_volume", 0.14)),
        "sfxWhooshFile": "run/sfx_whoosh.wav",
        "sfxPopFile": "run/sfx_pop.wav",
        "sfxHitFile": "run/sfx_hit.wav",
        "scenes": scene_props,
    }

    props_file = work_dir / "remotion_props.json"
    props_file.parent.mkdir(parents=True, exist_ok=True)
    props_file.write_text(json.dumps(props_payload, indent=2), encoding="utf-8")

    final_video_path.parent.mkdir(parents=True, exist_ok=True)
    npx_cmd = shutil.which("npx.cmd") or shutil.which("npx") or "npx"

    cmd = [
        npx_cmd,
        "remotion",
        "render",
        "src/index.ts",
        "MainShort",
        str(final_video_path),
        f"--props={props_file}",
        "--codec=h264",
        f"--crf={vcfg.get('crf', 19)}",
        "--audio-codec=aac",
        "--audio-bitrate=192k",
        "--gl=angle",
        "--log=warn",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(studio_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            # Retry once with default GL renderer (handles headless Linux CI cleanly)
            cmd_fallback = [c for c in cmd if not c.startswith("--gl=")]
            proc = subprocess.run(
                cmd_fallback,
                cwd=str(studio_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                tail = "\n".join((proc.stderr or proc.stdout).splitlines()[-30:])
                raise RuntimeError(f"Remotion render failed (code {proc.returncode}):\n{tail}")
    finally:
        shutil.rmtree(public_run_dir, ignore_errors=True)

    # Export crisp thumbnail cover frame from scene 2 (chart/data hero moment) or 1.4s
    thumb_path = final_video_path.with_suffix(".jpg")
    snap_time = min(1.4, max(0.3, total_sec * 0.08))
    run_ffmpeg(
        [
            "-ss",
            f"{snap_time:.2f}",
            "-i",
            str(final_video_path),
            "-vframes",
            "1",
            "-q:v",
            "2",
            str(thumb_path),
        ]
    )
    return final_video_path, thumb_path
