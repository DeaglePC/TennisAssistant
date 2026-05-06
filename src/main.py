from __future__ import annotations

import argparse
from pathlib import Path

from audio_utils import (
    extract_audio,
    probe_duration,
    require_ffmpeg,
    write_hit_events,
    write_rally_segments,
)
from cut_clips import cut_clip
from detect_coach_feedback import detect_coach_feedback
from detect_hit_sounds import detect_hit_sounds
from generate_review_index import generate_review_index
from generate_training_summary import generate_training_summary
from models import ReviewClip
from score_rallies import score_rallies
from segment_rallies import segment_rallies


def build_review_clips(
    video_path: Path,
    output_dir: Path,
    top_n: int,
    max_clip_sec: float,
    error_before_sec: float,
    error_after_sec: float,
    transcript_path: Path | None,
    duration_sec: float,
    rallies,
) -> list[ReviewClip]:
    clips_dir = output_dir / "clips"
    review_clips: list[ReviewClip] = []

    selected = rallies[:top_n]
    for segment in selected:
        end = min(segment.end_sec, segment.start_sec + max_clip_sec)
        clip_path = clips_dir / f"{segment.segment_id}.mp4"
        cut_clip(video_path, segment.start_sec, end, clip_path)
        review_clips.append(
            ReviewClip(
                clip_id=segment.segment_id,
                start_sec=segment.start_sec,
                end_sec=end,
                clip_type=segment.segment_type,
                hit_count=segment.hit_count,
                score=segment.score,
                focus=segment.focus,
                path=str(clip_path.relative_to(output_dir)),
            )
        )

        error_start = max(0.0, segment.end_sec - error_before_sec - error_after_sec)
        error_end = min(duration_sec, segment.end_sec + error_after_sec)
        error_id = f"error_before_{len([c for c in review_clips if c.clip_type == '失误前后']) + 1:03d}"
        error_path = clips_dir / f"{error_id}.mp4"
        cut_clip(video_path, error_start, error_end, error_path)
        review_clips.append(
            ReviewClip(
                clip_id=error_id,
                start_sec=error_start,
                end_sec=error_end,
                clip_type="失误前后",
                hit_count=segment.hit_count,
                score=max(0.0, segment.score - 8),
                focus="重点查看 rally 结束前 1-3 拍：准备是否慢、脚步是否到位、击球点是否偏晚。",
                path=str(error_path.relative_to(output_dir)),
            )
        )

    feedback_items = detect_coach_feedback(transcript_path, video_duration_sec=duration_sec)
    for feedback in feedback_items:
        clip_path = clips_dir / f"{feedback.feedback_id}.mp4"
        cut_clip(video_path, feedback.start_sec, feedback.end_sec, clip_path)
        review_clips.append(
            ReviewClip(
                clip_id=feedback.feedback_id,
                start_sec=feedback.start_sec,
                end_sec=feedback.end_sec,
                clip_type="教练点评",
                hit_count=0,
                score=80.0,
                focus=f"教练关键词：{feedback.keyword}。原文：{feedback.text}",
                path=str(clip_path.relative_to(output_dir)),
            )
        )

    return sorted(review_clips, key=lambda item: item.score, reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tennis training video review MVP.")
    parser.add_argument("video", type=Path, help="Input mp4 training video.")
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--transcript", type=Path, default=None, help="Optional txt/srt/vtt transcript.")
    parser.add_argument("--top-n", type=int, default=14)
    parser.add_argument("--min-hits", type=int, default=4)
    parser.add_argument("--long-rally-hits", type=int, default=8)
    parser.add_argument("--max-gap-sec", type=float, default=3.0)
    parser.add_argument("--max-clip-sec", type=float, default=45.0)
    parser.add_argument("--threshold-multiplier", type=float, default=3.2)
    args = parser.parse_args()

    video_path = args.video.resolve()
    output_dir = args.output.resolve()
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    require_ffmpeg()
    duration_sec = probe_duration(video_path)

    audio_path = output_dir / "work" / "audio.wav"
    extract_audio(video_path, audio_path)
    hit_events = detect_hit_sounds(audio_path, threshold_multiplier=args.threshold_multiplier)
    rallies = segment_rallies(
        hit_events,
        min_hits=args.min_hits,
        long_rally_hits=args.long_rally_hits,
        max_gap_sec=args.max_gap_sec,
        video_duration_sec=duration_sec,
    )
    scored_rallies = score_rallies(rallies, long_rally_hits=args.long_rally_hits)

    write_hit_events(output_dir / "hit_events.csv", hit_events)
    write_rally_segments(output_dir / "rally_segments.csv", scored_rallies)

    review_clips = build_review_clips(
        video_path=video_path,
        output_dir=output_dir,
        top_n=args.top_n,
        max_clip_sec=args.max_clip_sec,
        error_before_sec=5.0,
        error_after_sec=2.0,
        transcript_path=args.transcript.resolve() if args.transcript else None,
        duration_sec=duration_sec,
        rallies=scored_rallies,
    )

    generate_review_index(output_dir / "review_index.md", review_clips)
    generate_training_summary(
        output_dir / "training_summary.md",
        video_name=video_path.name,
        duration_sec=duration_sec,
        hit_count=len(hit_events),
        rallies=scored_rallies,
        clips=review_clips,
    )

    print(f"Detected hits: {len(hit_events)}")
    print(f"Rallies: {len(scored_rallies)}")
    print(f"Review clips: {len(review_clips)}")
    print(f"Output: {output_dir}")


if __name__ == "__main__":
    main()
