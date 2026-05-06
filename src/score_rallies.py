from __future__ import annotations

from dataclasses import replace

from models import RallySegment


def score_rallies(segments: list[RallySegment], long_rally_hits: int = 8) -> list[RallySegment]:
    scored: list[RallySegment] = []
    for segment in segments:
        duration = max(0.1, segment.end_sec - segment.start_sec)
        rhythm = segment.hit_count / duration
        long_bonus = 25 if segment.hit_count >= long_rally_hits else 0
        score = min(100.0, segment.hit_count * 7.5 + rhythm * 10 + long_bonus)
        scored.append(replace(segment, score=round(score, 2)))
    return sorted(scored, key=lambda item: item.score, reverse=True)
