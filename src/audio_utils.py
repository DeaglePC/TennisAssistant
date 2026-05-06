from __future__ import annotations

import csv
import math
import shutil
import subprocess
import wave
from pathlib import Path

from models import HitEvent, RallySegment


def require_ffmpeg() -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise RuntimeError(
            "Missing required command: "
            + ", ".join(missing)
            + ". Install FFmpeg and ensure it is available on PATH."
        )


def probe_duration(video_path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def extract_audio(video_path: Path, wav_path: Path, sample_rate: int = 16000) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-sample_fmt",
            "s16",
            str(wav_path),
        ],
        check=True,
    )


def read_wav_mono_i16(wav_path: Path) -> tuple[int, list[int]]:
    with wave.open(str(wav_path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("Expected mono 16-bit PCM wav.")
        sample_rate = wav.getframerate()
        frames = wav.readframes(wav.getnframes())
    samples = [
        int.from_bytes(frames[i : i + 2], "little", signed=True)
        for i in range(0, len(frames), 2)
    ]
    return sample_rate, samples


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil((pct / 100) * len(ordered)) - 1))
    return ordered[index]


def format_timestamp(seconds: float) -> str:
    seconds = max(0.0, seconds)
    whole = int(seconds)
    ms = int(round((seconds - whole) * 1000))
    h, rem = divmod(whole, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
    return f"{m:02d}:{s:02d}.{ms:03d}"


def write_hit_events(path: Path, events: list[HitEvent]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index", "time_sec", "timestamp", "energy"])
        for event in events:
            writer.writerow(
                [
                    event.index,
                    f"{event.time_sec:.3f}",
                    format_timestamp(event.time_sec),
                    f"{event.energy:.2f}",
                ]
            )


def write_rally_segments(path: Path, segments: list[RallySegment]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "segment_id",
                "start_sec",
                "end_sec",
                "start",
                "end",
                "hit_count",
                "score",
                "segment_type",
                "focus",
            ]
        )
        for segment in segments:
            writer.writerow(
                [
                    segment.segment_id,
                    f"{segment.start_sec:.3f}",
                    f"{segment.end_sec:.3f}",
                    format_timestamp(segment.start_sec),
                    format_timestamp(segment.end_sec),
                    segment.hit_count,
                    f"{segment.score:.2f}",
                    segment.segment_type,
                    segment.focus,
                ]
            )
