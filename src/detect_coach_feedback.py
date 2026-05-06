from __future__ import annotations

import argparse
import re
from pathlib import Path

from models import CoachFeedback

DEFAULT_KEYWORDS = [
    "击球点",
    "转肩",
    "脚步",
    "重心",
    "随挥",
    "早点",
    "准备",
    "引拍",
    "放松",
    "往前",
]


def parse_timestamp(value: str) -> float:
    parts = value.strip().replace(",", ".").split(":")
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    return float(parts[0])


def read_transcript_blocks(path: Path) -> list[tuple[float, float, str]]:
    text = path.read_text(encoding="utf-8-sig")
    if "-->" not in text:
        blocks = []
        for line in text.splitlines():
            match = re.match(r"^\s*(\d+(?::\d+){0,2}(?:[.,]\d+)?)\s+(.+)$", line)
            if match:
                start = parse_timestamp(match.group(1))
                blocks.append((start, start + 8, match.group(2).strip()))
        return blocks

    blocks: list[tuple[float, float, str]] = []
    chunks = re.split(r"\n\s*\n", text.strip())
    for chunk in chunks:
        lines = [line.strip() for line in chunk.splitlines() if line.strip()]
        time_line = next((line for line in lines if "-->" in line), "")
        if not time_line:
            continue
        left, right = [part.strip() for part in time_line.split("-->", 1)]
        body = " ".join(line for line in lines if line != time_line and not line.isdigit())
        blocks.append((parse_timestamp(left), parse_timestamp(right.split()[0]), body))
    return blocks


def detect_coach_feedback(
    transcript_path: Path | None,
    keywords: list[str] | None = None,
    context_before_sec: float = 8.0,
    context_after_sec: float = 8.0,
    video_duration_sec: float | None = None,
) -> list[CoachFeedback]:
    if transcript_path is None or not transcript_path.exists():
        return []
    keywords = keywords or DEFAULT_KEYWORDS
    matches: list[CoachFeedback] = []
    for start, end, text in read_transcript_blocks(transcript_path):
        keyword = next((word for word in keywords if word in text), "")
        if not keyword:
            continue
        clip_start = max(0.0, start - context_before_sec)
        clip_end = end + context_after_sec
        if video_duration_sec is not None:
            clip_end = min(video_duration_sec, clip_end)
        matches.append(
            CoachFeedback(
                feedback_id=f"coach_feedback_{len(matches) + 1:03d}",
                start_sec=clip_start,
                end_sec=clip_end,
                keyword=keyword,
                text=text,
            )
        )
    return matches


def main() -> None:
    parser = argparse.ArgumentParser(description="Detect coach feedback from transcript.")
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()
    for item in detect_coach_feedback(args.transcript):
        print(f"{item.feedback_id}: {item.keyword} {item.start_sec:.1f}-{item.end_sec:.1f} {item.text}")


if __name__ == "__main__":
    main()
