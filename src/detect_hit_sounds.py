from __future__ import annotations

import argparse
from pathlib import Path

from audio_utils import percentile, read_wav_mono_i16, write_hit_events
from models import HitEvent


def detect_hit_sounds(
    wav_path: Path,
    frame_ms: int = 25,
    min_hit_gap_sec: float = 0.35,
    threshold_multiplier: float = 3.2,
    threshold_floor: float = 900.0,
) -> list[HitEvent]:
    sample_rate, samples = read_wav_mono_i16(wav_path)
    frame_size = max(1, int(sample_rate * frame_ms / 1000))
    energies: list[float] = []
    for start in range(0, len(samples), frame_size):
        frame = samples[start : start + frame_size]
        if not frame:
            continue
        avg_abs = sum(abs(sample) for sample in frame) / len(frame)
        peak_abs = max(abs(sample) for sample in frame)
        energies.append(max(avg_abs, peak_abs * 0.35))

    baseline = percentile(energies, 65)
    threshold = max(threshold_floor, baseline * threshold_multiplier)
    min_gap_frames = max(1, int(min_hit_gap_sec * 1000 / frame_ms))

    events: list[HitEvent] = []
    last_frame = -min_gap_frames
    candidate_frame = -1
    candidate_energy = 0.0

    def flush_candidate() -> None:
        nonlocal candidate_frame, candidate_energy
        if candidate_frame >= 0:
            time_sec = (candidate_frame * frame_size) / sample_rate
            events.append(HitEvent(len(events) + 1, time_sec, candidate_energy))
            candidate_frame = -1
            candidate_energy = 0.0

    for frame_index, energy in enumerate(energies):
        if energy >= threshold and frame_index - last_frame >= min_gap_frames:
            candidate_frame = frame_index
            candidate_energy = energy
            last_frame = frame_index
        elif candidate_frame >= 0 and frame_index - candidate_frame <= 2:
            if energy > candidate_energy:
                candidate_frame = frame_index
                candidate_energy = energy
        elif candidate_frame >= 0:
            flush_candidate()

    flush_candidate()
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description="Detect likely tennis hit sounds.")
    parser.add_argument("wav", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output/hit_events.csv"))
    args = parser.parse_args()
    events = detect_hit_sounds(args.wav)
    write_hit_events(args.output, events)
    print(f"Detected {len(events)} hit events -> {args.output}")


if __name__ == "__main__":
    main()
