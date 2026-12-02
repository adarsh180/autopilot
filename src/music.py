"""Background music selector with zero-cost procedural ambient studio pad fallback."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from .ffmpeg_utils import run_ffmpeg


def prepare_music_bed(duration: float, out_path: Path, cfg: dict[str, Any]) -> Path:
    """Use a user-supplied royalty-free track from assets/music/ or synthesize a warm ambient bed."""
    root = Path(cfg["_root_dir"])
    music_dir = root / "assets" / "music"
    tracks = [
        p
        for p in (music_dir.glob("*") if music_dir.exists() else [])
        if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"}
    ]

    fade_out_start = max(0.0, duration - 1.5)
    if tracks:
        chosen = random.choice(tracks)
        run_ffmpeg(
            [
                "-stream_loop",
                "-1",
                "-i",
                str(chosen),
                "-t",
                f"{duration:.3f}",
                "-af",
                f"lowpass=f=4500,afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start:.3f}:d=1.5",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(out_path),
            ]
        )
        return out_path

    # Warm, subtle studio chord pad (A minor 9 ambient drone with gentle pulse, low-pass filtered)
    expr = (
        "0.22*sin(2*PI*110*t)"
        "+0.16*sin(2*PI*164.81*t)"
        "+0.14*sin(2*PI*220*t)*(0.7+0.3*sin(2*PI*0.25*t))"
        "+0.10*sin(2*PI*261.63*t)*(0.6+0.4*sin(2*PI*0.18*t))"
        "+0.08*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.32*t))"
    )
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"aevalsrc={expr}:s=44100:d={duration:.3f}",
            "-af",
            f"lowpass=f=900,highpass=f=60,afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out_start:.3f}:d=1.5",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(out_path),
        ]
    )
    return out_path
