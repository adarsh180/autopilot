"""Zero-cost studio sound design: transition whooshes, UI pop clicks, hook sub-bass hit, and modern rhythmic beat."""

from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path
from typing import Any

from .ffmpeg_utils import run_ffmpeg

SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: list[float]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.92 / max(peak, 1e-6)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s * scale))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(frames))
    return path


def generate_whoosh_sfx(out_path: Path) -> Path:
    """Crisp cinema whip-pan whoosh (bandpass-swept filtered noise + subtle pitch glide)."""
    dur = 0.34
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(42)
    # 1-pole smoothed noise for silky air whoosh (zero harsh static)
    low = 0.0
    low2 = 0.0
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        env = math.sin(math.pi * u) ** 1.6
        # Sweep filter cutoff up then down
        alpha = 0.04 + 0.28 * (math.sin(math.pi * u) ** 2)
        noise = rng.uniform(-1.0, 1.0)
        low += alpha * (noise - low)
        low2 += (alpha * 0.65) * (low - low2)
        air = low - low2 * 0.55
        sub = 0.25 * math.sin(2 * math.pi * (140 + 260 * math.sin(math.pi * u)) * t)
        samples.append((air * 0.9 + sub * 0.3) * env)
    return _write_wav(out_path, samples)


def generate_pop_sfx(out_path: Path) -> Path:
    """Snappy Apple/Framer-style UI pop click when stat cards spring in."""
    dur = 0.11
    n = int(SAMPLE_RATE * dur)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        env = math.exp(-t * 42.0) * min(1.0, t * 260.0)
        freq = 320.0 + 780.0 * math.exp(-u * 6.0)
        val = math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 1.5 * t)
        samples.append(val * env)
    return _write_wav(out_path, samples)


def generate_hook_hit_sfx(out_path: Path) -> Path:
    """Punchy cinematic sub-bass impact drop for the 0.0s hook slam."""
    dur = 0.65
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(7)
    samples: list[float] = []
    low = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 5.2) * min(1.0, t * 180.0)
        freq = 48.0 + 130.0 * math.exp(-t * 14.0)
        sub = math.sin(2 * math.pi * freq * t)
        # Transient punch click in first 25ms
        noise = rng.uniform(-1.0, 1.0)
        low += 0.22 * (noise - low)
        punch = low * math.exp(-t * 55.0) * 0.7
        samples.append((sub * 0.95 + punch) * env)
    return _write_wav(out_path, samples)


def generate_modern_beat(duration: float, out_path: Path, cfg: dict[str, Any]) -> Path:
    """Use user royalty-free track from assets/music/ OR synthesize a clean, pulsing 112 BPM tech beat."""
    root = Path(cfg["_root_dir"])
    music_dir = root / "assets" / "music"
    tracks = [
        p
        for p in (music_dir.glob("*") if music_dir.exists() else [])
        if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"}
    ]
    fade_out = max(0.0, duration - 1.2)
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
                f"lowpass=f=5000,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.3f}:d=1.2",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                str(out_path),
            ]
        )
        return out_path

    # Synthesize a sleek 112 BPM pulsing dark-tech bassline + warm sidechained chord pad + soft hi-hat pulse
    wav_tmp = out_path.with_suffix(".wav")
    bpm = 112.0
    beat_len = 60.0 / bpm
    n = int(SAMPLE_RATE * duration)
    rng = random.Random(108)
    # 4-bar minor chord roots (Am -> F -> C -> G)
    roots = [55.0, 43.65, 65.41, 49.0]
    samples: list[float] = []
    hp_prev = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        beat_idx = int(t / beat_len)
        beat_phase = (t % beat_len) / beat_len
        sub_phase = ((t % (beat_len / 2.0)) / (beat_len / 2.0))
        bar = (beat_idx // 4) % 4
        root_hz = roots[bar]

        # Soft punchy kick on beats 0 & 2
        kick = 0.0
        if beat_idx % 2 == 0 and beat_phase < 0.35:
            kt = beat_phase * beat_len
            kf = 45.0 + 85.0 * math.exp(-kt * 24.0)
            kick = 0.55 * math.sin(2 * math.pi * kf * kt) * math.exp(-kt * 16.0)

        # Rolling 8th-note synth bass pulse
        bass_env = math.exp(-sub_phase * 3.8)
        bass = 0.32 * (
            math.sin(2 * math.pi * root_hz * 2.0 * t)
            + 0.35 * math.sin(2 * math.pi * root_hz * 4.0 * t)
        ) * bass_env

        # Warm sidechained chord pad (ducks gently on each beat)
        sidechain = 0.35 + 0.65 * min(1.0, beat_phase * 2.2)
        pad = 0.14 * sidechain * (
            math.sin(2 * math.pi * root_hz * 4.0 * t)
            + 0.7 * math.sin(2 * math.pi * root_hz * 6.0 * t)
            + 0.5 * math.sin(2 * math.pi * root_hz * 7.5 * t)
        )

        # Crisp soft off-beat tick hi-hat
        raw_n = rng.uniform(-1.0, 1.0)
        hp = raw_n - hp_prev
        hp_prev = raw_n
        hat = 0.0
        if sub_phase < 0.12 and (beat_idx % 1 == 0):
            hat = 0.06 * hp * math.exp(-sub_phase * 38.0)

        # Master fade in/out
        env = min(1.0, t / 0.5) * min(1.0, max(0.0, (duration - t) / 1.2))
        samples.append((kick + bass + pad + hat) * env)

    _write_wav(wav_tmp, samples)
    run_ffmpeg(
        [
            "-i",
            str(wav_tmp),
            "-af",
            "lowpass=f=6500,highpass=f=38",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            str(out_path),
        ]
    )
    wav_tmp.unlink(missing_ok=True)
    return out_path


def prepare_all_audio_assets(duration: float, out_dir: Path, cfg: dict[str, Any]) -> dict[str, Path]:
    """Generate BGM + whoosh + pop + hook-hit SFX into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "bgm": generate_modern_beat(duration, out_dir / "bgm.m4a", cfg),
        "whoosh": generate_whoosh_sfx(out_dir / "sfx_whoosh.wav"),
        "pop": generate_pop_sfx(out_dir / "sfx_pop.wav"),
        "hit": generate_hook_hit_sfx(out_dir / "sfx_hit.wav"),
    }
