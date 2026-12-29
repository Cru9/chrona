"""Pure-Python harmonic WAV synthesizer and non-blocking Windows playback."""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import threading
import wave
from functools import lru_cache
from pathlib import Path

if sys.platform == "win32":
    import winsound
else:
    winsound = None  # type: ignore[assignment]

SAMPLE_RATE = 44100


def _samples_to_wav_bytes(samples: list[float], volume: float) -> bytes:
    gain = max(0.0, min(1.0, volume))
    peak = max((abs(s) for s in samples), default=1.0)
    scale = (32767.0 * 0.85 * gain) / max(peak, 1.0)

    pcm = bytearray(len(samples) * 2)
    pack_into = struct.pack_into
    for i, s in enumerate(samples):
        val = max(-32767, min(32767, int(s * scale)))
        pack_into("<h", pcm, i * 2, val)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))
    return buf.getvalue()


def _add_tone(
    buffer: list[float],
    start_sec: float,
    duration_sec: float,
    freq: float,
    harmonics: list[tuple[float, float]],
    attack: float = 0.012,
    decay_rate: float = 4.2,
    amp: float = 1.0,
    shimmer_hz: float = 0.0,
) -> None:
    start_idx = int(start_sec * SAMPLE_RATE)
    count = int(duration_sec * SAMPLE_RATE)
    end_idx = min(len(buffer), start_idx + count)
    two_pi = 2.0 * math.pi

    for i in range(start_idx, end_idx):
        t = (i - start_idx) / SAMPLE_RATE
        env = min(1.0, t / max(attack, 1e-4)) * math.exp(-decay_rate * t)
        if t > duration_sec - 0.04:
            env *= max(0.0, (duration_sec - t) / 0.04)
        if shimmer_hz > 0:
            env *= 0.88 + 0.12 * math.sin(two_pi * shimmer_hz * t)

        val = 0.0
        for mult, weight in harmonics:
            val += weight * math.sin(two_pi * freq * mult * t)
        buffer[i] += amp * env * val


@lru_cache(maxsize=48)
def synthesize_chime(profile: str, event: str, volume_bucket: int) -> bytes:
    vol = max(0.0, min(1.0, volume_bucket / 100.0))

    if event == "tick":
        duration = 0.032
        buf = [0.0] * int(duration * SAMPLE_RATE)
        _add_tone(
            buf,
            0.0,
            duration,
            freq=1380.0,
            harmonics=[(1.0, 0.72), (2.3, 0.28)],
            attack=0.001,
            decay_rate=115.0,
            amp=0.22,
        )
        return _samples_to_wav_bytes(buf, vol * 0.45)

    is_focus_done = event == "focus_done"

    if profile == "bowl":
        duration = 2.4
        buf = [0.0] * int(duration * SAMPLE_RATE)
        base = 396.0 if is_focus_done else 330.0
        _add_tone(
            buf,
            0.0,
            duration,
            freq=base,
            harmonics=[(1.0, 1.0), (2.756, 0.32), (5.404, 0.10)],
            attack=0.06,
            decay_rate=1.65,
            amp=0.95,
            shimmer_hz=2.7,
        )
        if is_focus_done:
            _add_tone(
                buf,
                0.28,
                duration - 0.28,
                freq=base * 1.5,
                harmonics=[(1.0, 0.7), (2.756, 0.16)],
                attack=0.05,
                decay_rate=2.0,
                amp=0.45,
                shimmer_hz=3.1,
            )
        return _samples_to_wav_bytes(buf, vol)

    if profile == "chord":
        duration = 1.85
        buf = [0.0] * int(duration * SAMPLE_RATE)
        notes = (
            [523.25, 659.25, 783.99, 987.77]
            if is_focus_done
            else [587.33, 659.25, 880.0]
        )
        for idx, freq in enumerate(notes):
            _add_tone(
                buf,
                idx * 0.11,
                duration - idx * 0.11,
                freq=freq,
                harmonics=[(1.0, 1.0), (2.0, 0.24), (3.0, 0.08)],
                attack=0.015,
                decay_rate=2.7,
                amp=0.65,
            )
        return _samples_to_wav_bytes(buf, vol)

    if profile == "pulse":
        duration = 0.75
        buf = [0.0] * int(duration * SAMPLE_RATE)
        freqs = [880.0, 1174.66] if is_focus_done else [783.99, 659.25]
        for idx, freq in enumerate(freqs):
            _add_tone(
                buf,
                idx * 0.20,
                0.22,
                freq=freq,
                harmonics=[(1.0, 1.0), (2.0, 0.14)],
                attack=0.008,
                decay_rate=9.0,
                amp=0.85,
            )
        return _samples_to_wav_bytes(buf, vol)

    # Default "bell"
    duration = 1.65
    buf = [0.0] * int(duration * SAMPLE_RATE)
    notes = [659.25, 880.0] if is_focus_done else [523.25, 659.25]
    for idx, freq in enumerate(notes):
        _add_tone(
            buf,
            idx * 0.22,
            duration - idx * 0.22,
            freq=freq,
            harmonics=[(1.0, 1.0), (2.0, 0.34), (3.0, 0.12), (4.2, 0.05)],
            attack=0.008,
            decay_rate=3.1,
            amp=0.85,
        )
    return _samples_to_wav_bytes(buf, vol)


class AudioEngine:
    """Asynchronous Windows WAV chime playback via cached temp WAV files."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self._cache_dir = cache_dir or (Path(tempfile.gettempdir()) / "chrona_audio_v1")
        self._lock = threading.Lock()

    def _cached_wav_path(self, profile: str, event: str, bucket: int, wav_bytes: bytes) -> Path:
        safe_profile = "".join(ch for ch in profile if ch.isalnum() or ch == "_") or "bell"
        safe_event = "".join(ch for ch in event if ch.isalnum() or ch == "_") or "done"
        target = self._cache_dir / f"{safe_profile}_{safe_event}_{bucket}.wav"
        if target.exists() and target.stat().st_size == len(wav_bytes):
            return target

        with self._lock:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.stat().st_size != len(wav_bytes):
                tmp = target.with_suffix(f".{threading.get_ident()}.tmp")
                tmp.write_bytes(wav_bytes)
                tmp.replace(target)
        return target

    def stop(self) -> None:
        if winsound is None:
            return
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except RuntimeError:
            pass

    def play(self, profile: str, event: str, volume: int) -> bool:
        """Play a synthesized chime asynchronously on Windows. Returns True if playback started."""
        if volume <= 0 or winsound is None:
            return False
        bucket = max(5, min(100, int(round(volume / 5.0) * 5)))
        wav_bytes = synthesize_chime(profile, event, bucket)

        # CPython's winsound.PlaySound rejects SND_MEMORY | SND_ASYNC with RuntimeError.
        # Playing from a cached temp WAV file with SND_FILENAME | SND_ASYNC is truly
        # non-blocking, interruptible, and avoids spawning threads on every tick.
        try:
            wav_path = self._cached_wav_path(profile, event, bucket, wav_bytes)
            winsound.PlaySound(
                str(wav_path),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
            return True
        except (OSError, RuntimeError):
            pass

        # Fallback: play synchronously from memory on a daemon thread so the UI never blocks.
        def _play_sync() -> None:
            try:
                winsound.PlaySound(
                    wav_bytes,
                    winsound.SND_MEMORY | winsound.SND_NODEFAULT,
                )
            except RuntimeError:
                pass

        threading.Thread(target=_play_sync, daemon=True).start()
        return True
