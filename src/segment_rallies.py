from __future__ import annotations

from models import HitEvent, RallySegment


def segment_rallies(
    events: list[HitEvent],
    min_hits: int = 4,
    long_rally_hits: int = 8,
    max_gap_sec: float = 3.0,
    pre_roll_sec: float = 2.0,
    post_roll_sec: float = 2.0,
    video_duration_sec: float | None = None,
) -> list[RallySegment]:
    if not events:
        return []

    groups: list[list[HitEvent]] = []
    current = [events[0]]
    for event in events[1:]:
        if event.time_sec - current[-1].time_sec <= max_gap_sec:
            current.append(event)
        else:
            groups.append(current)
            current = [event]
    groups.append(current)

    segments: list[RallySegment] = []
    for group in groups:
        if len(group) < min_hits:
            continue
        start = max(0.0, group[0].time_sec - pre_roll_sec)
        end = group[-1].time_sec + post_roll_sec
        if video_duration_sec is not None:
            end = min(video_duration_sec, end)
        segment_type = "长回合" if len(group) >= long_rally_hits else "完整 rally"
        focus = (
            "优先查看第 4-10 拍动作是否变形，关注脚步恢复和击球点。"
            if len(group) >= long_rally_hits
            else "观察准备、转肩、击球点和随挥恢复是否稳定。"
        )
        segments.append(
            RallySegment(
                segment_id=f"rally_{len(segments) + 1:03d}",
                start_sec=start,
                end_sec=end,
                hit_count=len(group),
                score=0.0,
                segment_type=segment_type,
                focus=focus,
            )
        )
    return segments
