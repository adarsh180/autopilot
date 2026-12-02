"""Pro 1080x1920 30fps vertical video composer with Pillow editorial overlays, karaoke captions, and -14 LUFS audio."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .captions import build_karaoke_ass
from .ffmpeg_utils import run_ffmpeg
from .media_fetcher import SceneMedia
from .music import prepare_music_bed
from .scriptwriter import ScenePlan, VideoStoryboard
from .voiceover import SceneAudio


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        return (255, 184, 0)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _render_scene_overlay(
    scene: ScenePlan,
    out_path: Path,
    cfg: dict[str, Any],
) -> Path:
    """Render a transparent RGBA overlay with subtle gradient vignette, glassmorphism badge, and brand handle."""
    vcfg = cfg["video"]
    width = int(vcfg.get("width", 1080))
    height = int(vcfg.get("height", 1920))
    accent_rgb = _hex_to_rgb(vcfg.get("accent_color_hex", "#FFB800"))

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Soft top & bottom gradient vignettes for razor-sharp readability
    for y in range(0, 320, 4):
        alpha = int(150 * (1.0 - y / 320.0) ** 1.4)
        draw.rectangle([(0, y), (width, y + 4)], fill=(5, 8, 16, alpha))

    for y in range(height - 760, height, 4):
        t = (y - (height - 760)) / 760.0
        alpha = int(205 * (t ** 1.3))
        draw.rectangle([(0, y), (width, y + 4)], fill=(5, 8, 16, alpha))

    # 2. Subtle brand watermark at top-left (below progress bar)
    if vcfg.get("show_watermark", True):
        handle = cfg["brand"].get("handle", "@TechMoneyPulse")
        wm_font = _load_font(28, bold=True)
        draw.text((54, 58), handle, font=wm_font, fill=(255, 255, 255, 165))

    # 3. Crisp glassmorphism callout badge in upper safe zone
    if vcfg.get("show_scene_badges", True) and (scene.badge_label or scene.badge_value):
        label_font = _load_font(28, bold=True)
        val_font = _load_font(52, bold=True)

        label_text = scene.badge_label.upper()
        val_text = scene.badge_value

        l_bbox = draw.textbbox((0, 0), label_text, font=label_font) if label_text else (0, 0, 0, 0)
        v_bbox = draw.textbbox((0, 0), val_text, font=val_font) if val_text else (0, 0, 0, 0)
        l_w, l_h = l_bbox[2] - l_bbox[0], l_bbox[3] - l_bbox[1]
        v_w, v_h = v_bbox[2] - v_bbox[0], v_bbox[3] - v_bbox[1]

        pad_x = 46
        pad_y = 26
        gap = 12 if (label_text and val_text) else 0
        box_w = min(width - 120, max(l_w, v_w) + pad_x * 2)
        box_h = l_h + v_h + gap + pad_y * 2

        x0 = (width - box_w) // 2
        y0 = 185
        x1 = x0 + box_w
        y1 = y0 + box_h

        # Dark frosted card + accent border + top accent bar
        draw.rounded_rectangle(
            [(x0, y0), (x1, y1)],
            radius=28,
            fill=(10, 14, 24, 188),
            outline=(*accent_rgb, 210),
            width=3,
        )
        draw.rounded_rectangle(
            [(x0 + 36, y0 - 4), (x1 - 36, y0 + 5)],
            radius=4,
            fill=(*accent_rgb, 255),
        )

        cur_y = y0 + pad_y
        if label_text:
            draw.text(((width - l_w) // 2, cur_y), label_text, font=label_font, fill=(*accent_rgb, 255))
            cur_y += l_h + gap
        if val_text:
            draw.text(((width - v_w) // 2, cur_y), val_text, font=val_font, fill=(255, 255, 255, 255))

    overlay.save(out_path)
    return out_path


def _render_single_scene(
    scene: ScenePlan,
    media: SceneMedia,
    audio: SceneAudio,
    work_dir: Path,
    cfg: dict[str, Any],
) -> Path:
    vcfg = cfg["video"]
    width = int(vcfg.get("width", 1080))
    height = int(vcfg.get("height", 1920))
    fps = int(vcfg.get("fps", 30))
    dur = audio.duration

    overlay_png = _render_scene_overlay(scene, work_dir / f"overlay_{scene.index:02d}.png", cfg)
    out_clip = work_dir / f"clip_{scene.index:02d}.mp4"

    if media.is_video:
        # Loop seamlessly if stock clip is shorter than narration, smart center-crop to 1080x1920, subtle color polish
        vf = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps={fps},setsar=1,"
            f"eq=brightness=-0.05:contrast=1.08:saturation=1.12[bg];"
            f"[bg][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
        )
        run_ffmpeg(
            [
                "-stream_loop",
                "-1",
                "-i",
                str(media.media_path),
                "-loop",
                "1",
                "-i",
                str(overlay_png),
                "-i",
                str(audio.audio_path),
                "-filter_complex",
                vf,
                "-map",
                "[v]",
                "-map",
                "2:a",
                "-t",
                f"{dur:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(out_clip),
            ]
        )
    else:
        # Subtle smooth Ken Burns zoompan on crisp editorial backdrop + overlay
        total_frames = max(1, int(round(dur * fps)) + 2)
        direction = 1 if scene.index % 2 == 1 else -1
        zoom_expr = (
            "min(zoom+0.0009,1.12)" if direction == 1 else "if(eq(on,1),1.12,max(zoom-0.0009,1.0))"
        )
        vf = (
            f"[0:v]scale=1240:2204,zoompan=z='{zoom_expr}':d={total_frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={fps},setsar=1[bg];"
            f"[bg][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
        )
        run_ffmpeg(
            [
                "-i",
                str(media.media_path),
                "-loop",
                "1",
                "-i",
                str(overlay_png),
                "-i",
                str(audio.audio_path),
                "-filter_complex",
                vf,
                "-map",
                "[v]",
                "-map",
                "2:a",
                "-t",
                f"{dur:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(out_clip),
            ]
        )
    return out_clip


def compose_final_video(
    storyboard: VideoStoryboard,
    scene_media: list[SceneMedia],
    scene_audios: list[SceneAudio],
    work_dir: Path,
    final_video_path: Path,
    cfg: dict[str, Any],
) -> tuple[Path, Path]:
    """Assemble all scenes, burn karaoke captions + top progress bar, mix studio audio, and export thumbnail."""
    work_dir.mkdir(parents=True, exist_ok=True)
    vcfg = cfg["video"]
    width = int(vcfg.get("width", 1080))
    crf = str(vcfg.get("crf", 20))
    preset = str(vcfg.get("preset", "medium"))
    bg_vol = float(vcfg.get("background_music_volume", 0.09))
    accent_hex = vcfg.get("accent_color_hex", "#FFB800").lstrip("#")

    # 1. Render each beat-synced scene clip
    media_by_idx = {m.scene_index: m for m in scene_media}
    audio_by_idx = {a.scene_index: a for a in scene_audios}
    clip_paths: list[Path] = []
    for scene in storyboard.scenes:
        clip = _render_single_scene(
            scene=scene,
            media=media_by_idx[scene.index],
            audio=audio_by_idx[scene.index],
            work_dir=work_dir,
            cfg=cfg,
        )
        clip_paths.append(clip)

    # 2. Concatenate scene clips tightly
    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.name}'" for p in clip_paths) + "\n",
        encoding="utf-8",
    )
    stitched_path = work_dir / "stitched.mp4"
    run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_txt.name,
            "-c",
            "copy",
            stitched_path.name,
        ],
        cwd=work_dir,
    )

    total_duration = sum(a.duration for a in scene_audios)

    # 3. Generate synced karaoke ASS subtitles inside work_dir (relative path avoids Windows escaping issues)
    ass_path = build_karaoke_ass(scene_audios, work_dir / "captions.ass", cfg)

    # 4. Prepare ambient studio music bed
    music_path = prepare_music_bed(total_duration, work_dir / "music_bed.m4a", cfg)

    # 5. Final polish pass: ASS captions + animated top progress bar + -14 LUFS loudness mix
    v_filters = [f"[0:v]ass={ass_path.name}"]
    if vcfg.get("show_progress_bar", True):
        # Smooth progress bar across top 10px
        v_filters.append(
            f"[vcap];color=c=0x{accent_hex}:s={width}x10:d={total_duration:.3f}[bar];"
            f"[vcap][bar]overlay=x='-W+(W*t/{max(total_duration, 0.1):.3f})':y=0:shortest=1,format=yuv420p[vout]"
        )
        video_chain = "".join(v_filters)
    else:
        video_chain = f"[0:v]ass={ass_path.name},format=yuv420p[vout]"

    audio_chain = (
        f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[voice];"
        f"[1:a]volume={bg_vol:.3f}[bgm];"
        f"[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[aout]"
    )

    final_video_path.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-i",
            stitched_path.name,
            "-i",
            music_path.name,
            "-filter_complex",
            f"{video_chain};{audio_chain}",
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            crf,
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(final_video_path),
        ],
        cwd=work_dir,
    )

    # 6. Export crisp thumbnail cover frame at 1.2s
    thumb_path = final_video_path.with_suffix(".jpg")
    run_ffmpeg(
        [
            "-ss",
            f"{min(1.2, max(0.2, total_duration * 0.1)):.2f}",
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
