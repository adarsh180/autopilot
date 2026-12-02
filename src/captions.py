"""Karaoke-style word-highlighted ASS subtitle generator for high-retention Shorts/Reels."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .voiceover import SceneAudio, WordTiming


def _hex_to_ass_bgr(hex_color: str) -> str:
    """Convert #RRGGBB to ASS &H00BBGGRR& color."""
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        cleaned = "FFB800"
    rr, gg, bb = cleaned[0:2], cleaned[2:4], cleaned[4:6]
    return f"&H00{bb}{gg}{rr}&"


def _fmt_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hrs}:{mins:02d}:{secs:05.2f}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def _chunk_words(words: list[WordTiming], max_per_chunk: int = 3) -> list[list[WordTiming]]:
    chunks: list[list[WordTiming]] = []
    cur: list[WordTiming] = []
    for w in words:
        cur.append(w)
        char_len = sum(len(x.text) for x in cur) + len(cur)
        ends_clause = w.text.endswith((".", "!", "?", ",", ":", ";"))
        if len(cur) >= max_per_chunk or char_len >= 18 or (ends_clause and len(cur) >= 2):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def build_karaoke_ass(
    scene_audios: list[SceneAudio],
    out_path: Path,
    cfg: dict[str, Any],
) -> Path:
    """Create a strictly non-overlapping ASS subtitle file with active-word gold highlights."""
    vcfg = cfg["video"]
    width = int(vcfg.get("width", 1080))
    height = int(vcfg.get("height", 1920))
    font_name = vcfg.get("caption_font", "Arial")
    font_size = int(vcfg.get("caption_font_size", 74))
    margin_v = int(vcfg.get("caption_margin_bottom", 430))
    chunk_size = int(vcfg.get("caption_words_per_chunk", 3))
    accent_bgr = _hex_to_ass_bgr(vcfg.get("accent_color_hex", "#FFB800"))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,{font_name},{font_size},&H00FFFFFF&,{accent_bgr},&H000A0A0A&,&H90000000&,-1,0,0,0,100,100,1,0,1,6,4,2,80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw_events: list[list[Any]] = []
    time_offset = 0.0

    for sa in scene_audios:
        chunks = _chunk_words(sa.words, max_per_chunk=chunk_size)
        for chunk in chunks:
            for active_idx, active_word in enumerate(chunk):
                start_t = time_offset + max(0.0, active_word.start)
                if active_idx + 1 < len(chunk):
                    end_t = time_offset + chunk[active_idx + 1].start
                else:
                    end_t = min(time_offset + sa.duration, time_offset + active_word.end + 0.05)

                styled_tokens: list[str] = []
                for idx, tok in enumerate(chunk):
                    word_upper = _escape_ass(tok.text.upper())
                    if idx == active_idx:
                        styled_tokens.append(
                            f"{{\\c{accent_bgr}\\fscx108\\fscy108\\t(0,80,\\fscx103\\fscy103)}}{word_upper}{{\\r}}"
                        )
                    else:
                        styled_tokens.append(word_upper)

                line_text = " ".join(styled_tokens)
                raw_events.append([start_t, max(start_t + 0.04, end_t), line_text])
        time_offset += sa.duration

    # Strictly clamp every event so NO two captions can ever overlap by even 1ms
    events: list[str] = []
    for i, (start_t, end_t, line_text) in enumerate(raw_events):
        if i + 1 < len(raw_events):
            next_start = raw_events[i + 1][0]
            end_t = min(end_t, next_start)
        if end_t <= start_t + 0.01:
            continue
        events.append(
            f"Dialogue: 0,{_fmt_ass_time(start_t)},{_fmt_ass_time(end_t)},Karaoke,,0,0,0,,{line_text}"
        )

    out_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_path
