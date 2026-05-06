from __future__ import annotations

from pathlib import Path

from audio_utils import format_timestamp
from models import ReviewClip


def generate_review_index(path: Path, clips: list[ReviewClip]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 网球训练复盘索引",
        "",
        "| 片段编号 | 时间戳 | 片段类型 | 击球数 | 分数 | 推荐复盘重点 | 文件路径 |",
        "| --- | --- | --- | ---: | ---: | --- | --- |",
    ]
    for clip in clips:
        timestamp = f"{format_timestamp(clip.start_sec)} - {format_timestamp(clip.end_sec)}"
        lines.append(
            f"| {clip.clip_id} | {timestamp} | {clip.clip_type} | {clip.hit_count} | "
            f"{clip.score:.1f} | {clip.focus} | `{clip.path}` |"
        )
    if not clips:
        lines.append("| - | - | - | 0 | 0 | 未检测到满足条件的片段，请降低阈值或检查音频质量。 | - |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
