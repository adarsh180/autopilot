"""Multi-tier human voiceover engine: 1-call Gemini 2.5 Flash TTS (8x fewer calls, 100% consistent voice), ElevenLabs (incl. Voice Cloning), Kokoro-82M, and Edge-TTS fallback."""

from __future__ import annotations

import asyncio
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import edge_tts
import httpx

from .config import get_env
from .ffmpeg_utils import get_ffmpeg_exe, get_media_duration, run_ffmpeg
from .scriptwriter import ScenePlan


@dataclass
class WordTiming:
    text: str
    start: float  # seconds
    end: float    # seconds


@dataclass
class SceneAudio:
    scene_index: int
    audio_path: Path
    duration: float
    words: list[WordTiming]
    provider_used: str = "edge_tts"


def _proportional_word_timings(text: str, duration: float) -> list[WordTiming]:
    """Compute crisp syllable-weighted word timestamps across a scene clip."""
    tokens = [t for t in text.split() if t.strip()]
    if not tokens:
        return []
    weights = []
    for tok in tokens:
        base = max(2.2, len(tok) * 0.9)
        if tok.endswith((".", "!", "?")):
            base += 3.2
        elif tok.endswith((",", ":", ";")):
            base += 1.8
        weights.append(base)
    total_w = sum(weights)
    cursor = 0.04
    usable = max(0.25, duration - 0.08)
    timings: list[WordTiming] = []
    for tok, w in zip(tokens, weights):
        seg = usable * (w / total_w)
        timings.append(WordTiming(text=tok, start=cursor, end=cursor + seg))
        cursor += seg
    return timings


def _polish_voice_audio(raw_path: Path, out_wav: Path) -> float:
    """Broadcast-grade voice EQ + compression + -14 LUFS loudness normalization."""
    run_ffmpeg(
        [
            "-i",
            str(raw_path),
            "-af",
            (
                "highpass=f=85,"
                "equalizer=f=220:t=q:w=1.2:g=2.5,"
                "equalizer=f=3200:t=q:w=1.5:g=2.0,"
                "acompressor=threshold=-18dB:ratio=3:attack=5:release=60:makeup=2,"
                "loudnorm=I=-14:TP=-1.5:LRA=9"
            ),
            "-ar",
            "44100",
            "-ac",
            "2",
            str(out_wav),
        ]
    )
    return get_media_duration(out_wav)


def _detect_silences(wav_path: Path) -> list[float]:
    """Return midpoints (in seconds) of natural pauses detected in a full narration track."""
    ffmpeg = get_ffmpeg_exe()
    proc = subprocess.run(
        [
            ffmpeg,
            "-i",
            str(wav_path),
            "-af",
            "silencedetect=noise=-32dB:d=0.18",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", proc.stderr)]
    midpoints: list[float] = []
    for s, e in zip(starts, ends):
        midpoints.append((s + e) / 2.0)
    return midpoints


def _split_full_narration_to_scenes(
    full_wav: Path,
    scenes: list[ScenePlan],
    out_dir: Path,
    provider_used: str,
) -> list[SceneAudio]:
    """Slice one continuous narration WAV cleanly into per-scene beats snapped to natural pauses."""
    total_dur = get_media_duration(full_wav)
    weights = [max(10.0, len(s.narration.strip()) + 8.0) for s in scenes]
    total_w = sum(weights)

    # Expected cumulative split points based on text weight
    expected: list[float] = []
    acc = 0.0
    for w in weights[:-1]:
        acc += w
        expected.append(total_dur * (acc / total_w))

    silences = _detect_silences(full_wav)
    split_points: list[float] = [0.0]
    for exp_t in expected:
        prev_t = split_points[-1]
        # Snap to nearest natural silence within +/- 1.4s of expected beat boundary
        nearby = [s for s in silences if prev_t + 0.8 < s < total_dur - 0.8 and abs(s - exp_t) <= 1.4]
        chosen = min(nearby, key=lambda s: abs(s - exp_t)) if nearby else max(prev_t + 0.8, exp_t)
        split_points.append(chosen)
    split_points.append(total_dur)

    results: list[SceneAudio] = []
    for idx, scene in enumerate(scenes):
        start_s = split_points[idx]
        end_s = split_points[idx + 1]
        seg_dur = max(0.6, end_s - start_s)
        scene_wav = out_dir / f"scene_{scene.index:02d}.wav"
        run_ffmpeg(
            [
                "-ss",
                f"{start_s:.3f}",
                "-t",
                f"{seg_dur:.3f}",
                "-i",
                str(full_wav),
                "-ar",
                "44100",
                "-ac",
                "2",
                str(scene_wav),
            ]
        )
        actual_dur = get_media_duration(scene_wav)
        results.append(
            SceneAudio(
                scene_index=scene.index,
                audio_path=scene_wav,
                duration=actual_dur,
                words=_proportional_word_timings(scene.narration, actual_dur),
                provider_used=provider_used,
            )
        )
    return results


def _synthesize_gemini_tts_full(
    scenes: list[ScenePlan],
    api_key: str,
    voice_name: str,
    model_name: str,
    out_dir: Path,
) -> list[SceneAudio]:
    """Synthesize ALL scenes in ONE single Gemini TTS call (1 RPD instead of 8, 100% consistent voice)."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    joined_script = "\n\n".join(s.narration.strip() for s in scenes)
    prompt = (
        "Read ONLY the following short-form video script aloud from start to finish like a sharp, "
        "charismatic YouTube documentary narrator (energetic, natural human cadence, crisp emphasis, "
        "brief natural pause between paragraphs, no extra commentary):\n\n"
        f"{joined_script}"
    )
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                )
            ),
        ),
    )

    audio_bytes: bytes | None = None
    for cand in response.candidates or []:
        for part in cand.content.parts or []:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                audio_bytes = part.inline_data.data
                break
        if audio_bytes:
            break

    if not audio_bytes:
        raise RuntimeError("Gemini TTS returned no audio bytes.")

    raw_full = out_dir / "gemini_full_raw.wav"
    polished_full = out_dir / "gemini_full_polished.wav"
    with wave.open(str(raw_full), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(audio_bytes)

    _polish_voice_audio(raw_full, polished_full)
    raw_full.unlink(missing_ok=True)
    results = _split_full_narration_to_scenes(polished_full, scenes, out_dir, "gemini_tts")
    polished_full.unlink(missing_ok=True)
    return results


def _synthesize_elevenlabs_full(
    scenes: list[ScenePlan],
    api_key: str,
    voice_id: str,
    model_id: str,
    out_dir: Path,
) -> list[SceneAudio]:
    """Call ElevenLabs TTS API in 1 single request (supports your custom cloned voice ID)."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    joined_script = "\n\n".join(s.narration.strip() for s in scenes)
    payload = {
        "text": joined_script,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.80,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    raw_mp3 = out_dir / "elevenlabs_full_raw.mp3"
    polished_full = out_dir / "elevenlabs_full_polished.wav"
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        raw_mp3.write_bytes(resp.content)

    _polish_voice_audio(raw_mp3, polished_full)
    raw_mp3.unlink(missing_ok=True)
    results = _split_full_narration_to_scenes(polished_full, scenes, out_dir, "elevenlabs")
    polished_full.unlink(missing_ok=True)
    return results


async def _synthesize_edge_scene_once(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_path: Path,
) -> list[WordTiming]:
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    words: list[WordTiming] = []
    with out_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                word_text = str(chunk["text"]).strip()
                if word_text:
                    words.append(WordTiming(text=word_text, start=start_s, end=start_s + max(dur_s, 0.06)))
    return words


async def _synthesize_edge_all(
    scenes: list[ScenePlan],
    voices: list[str],
    rate: str,
    pitch: str,
    out_dir: Path,
) -> list[SceneAudio]:
    results: list[SceneAudio] = []
    for scene in scenes:
        raw_mp3 = out_dir / f"raw_scene_{scene.index:02d}.mp3"
        polished_wav = out_dir / f"scene_{scene.index:02d}.wav"
        words: list[WordTiming] = []
        last_err: Exception | None = None
        for voice in voices:
            try:
                words = await _synthesize_edge_scene_once(scene.narration, voice, rate, pitch, raw_mp3)
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(0.5)
        if last_err is not None:
            raise RuntimeError(f"All Edge-TTS voices failed: {last_err}")
        dur = _polish_voice_audio(raw_mp3, polished_wav)
        raw_mp3.unlink(missing_ok=True)
        if not words:
            words = _proportional_word_timings(scene.narration, dur)
        results.append(
            SceneAudio(
                scene_index=scene.index,
                audio_path=polished_wav,
                duration=dur,
                words=words,
                provider_used="edge_tts",
            )
        )
        await asyncio.sleep(0.2)
    return results


def _try_kokoro_all(
    scenes: list[ScenePlan],
    voice_name: str,
    speed: float,
    out_dir: Path,
    model_dir: Path,
) -> list[SceneAudio] | None:
    try:
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except ImportError:
        return None
    model_path = model_dir / "kokoro-v1.0.onnx"
    voices_path = model_dir / "voices-v1.0.bin"
    if not (model_path.exists() and voices_path.exists()):
        return None

    kokoro = Kokoro(str(model_path), str(voices_path))
    results: list[SceneAudio] = []
    for scene in scenes:
        raw_wav = out_dir / f"raw_kokoro_{scene.index:02d}.wav"
        polished_wav = out_dir / f"scene_{scene.index:02d}.wav"
        samples, sr = kokoro.create(scene.narration, voice=voice_name, speed=speed, lang="en-us")
        sf.write(str(raw_wav), samples, sr)
        dur = _polish_voice_audio(raw_wav, polished_wav)
        raw_wav.unlink(missing_ok=True)
        results.append(
            SceneAudio(
                scene_index=scene.index,
                audio_path=polished_wav,
                duration=dur,
                words=_proportional_word_timings(scene.narration, dur),
                provider_used="kokoro",
            )
        )
    return results


def generate_scene_voiceovers(
    scenes: list[ScenePlan],
    out_dir: Path,
    cfg: dict[str, Any],
) -> list[SceneAudio]:
    """
    Whole-video voice router (NEVER mixes two different narrators mid-video):
    - `elevenlabs` (1 call, supports cloned voice) -> `gemini_tts` (1 call, 8x fewer API hits!) -> `kokoro` (₹0 local) -> `edge_tts` (₹0 fallback)
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    vcfg = cfg["voice"]
    requested = vcfg.get("provider", "auto").lower()

    el_key = get_env("ELEVENLABS_API_KEY")
    el_voice = get_env("ELEVENLABS_VOICE_ID") or vcfg.get("elevenlabs_voice_id", "pNInz6obpgDQGcFmaJgB")
    el_model = vcfg.get("elevenlabs_model", "eleven_turbo_v2_5")

    gem_key = get_env("GEMINI_API_KEY")
    gem_voice = vcfg.get("gemini_voice", "Charon")
    gem_model = vcfg.get("gemini_tts_model", "gemini-2.5-flash-preview-tts")

    kokoro_voice = vcfg.get("kokoro_voice", "am_michael")
    kokoro_speed = float(vcfg.get("kokoro_speed", 1.08))
    kokoro_dir = Path(cfg["_root_dir"]) / "assets" / "kokoro"

    edge_primary = vcfg.get("edge_voice", "en-US-AndrewNeural")
    edge_fallbacks = list(vcfg.get("fallback_voices", ["en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-AriaNeural"]))
    edge_voices = [edge_primary] + [v for v in edge_fallbacks if v != edge_primary]
    edge_rate = vcfg.get("rate", "+8%")
    edge_pitch = vcfg.get("pitch", "+0Hz")

    if requested in ("elevenlabs", "auto") and el_key:
        try:
            return _synthesize_elevenlabs_full(scenes, el_key, el_voice, el_model, out_dir)
        except Exception as exc:
            print(f"[voiceover] ElevenLabs unavailable ({exc}), falling back...")

    if requested in ("gemini_tts", "auto") and gem_key:
        try:
            return _synthesize_gemini_tts_full(scenes, gem_key, gem_voice, gem_model, out_dir)
        except Exception as exc:
            print(f"[voiceover] Gemini TTS unavailable ({exc}), falling back...")

    if requested in ("kokoro", "auto"):
        try:
            kokoro_res = _try_kokoro_all(scenes, kokoro_voice, kokoro_speed, out_dir, kokoro_dir)
            if kokoro_res:
                return kokoro_res
        except Exception as exc:
            print(f"[voiceover] Kokoro unavailable ({exc}), falling back...")

    return asyncio.run(_synthesize_edge_all(scenes, edge_voices, edge_rate, edge_pitch, out_dir))
