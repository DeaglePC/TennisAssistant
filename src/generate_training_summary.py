from __future__ import annotations

from pathlib import Path

from audio_utils import format_timestamp
from models import ReviewClip, RallySegment


def generate_training_summary(
    path: Path,
    video_name: str,
    duration_sec: float,
    hit_count: int,
    rallies: list[RallySegment],
    clips: list[ReviewClip],
) -> None:
    long_rallies = [item for item in rallies if item.hit_count >= 8]
    coach_clips = [item for item in clips if item.clip_type == "教练点评"]
    level = "已具备基础对拉能力" if rallies else "未形成足够连续的有效 rally"
    stability = (
        "连续多拍能力开始出现，可重点观察第 4 拍后的动作保持。"
        if long_rallies
        else "连续多拍样本不足，下一次训练可先追求 4-6 拍稳定回合。"
    )

    lines = [
        "# 本次训练总结",
        "",
        "## 训练概览",
        "",
        f"- 视频：{video_name}",
        f"- 原视频时长：{format_timestamp(duration_sec)}",
        f"- 疑似击球数：{hit_count}",
        f"- 有效 rally 数：{len(rallies)}",
        f"- 推荐复盘片段数：{len(clips)}",
        f"- 长回合数：{len(long_rallies)}",
        f"- 教练点评片段数：{len(coach_clips)}",
        "",
        "## 当前水平判断",
        "",
        f"- 基础对拉能力：{level}",
        f"- 动作稳定性：{stability}",
        "- 连续多拍能力：优先查看长回合和失误前片段，确认准备、脚步和击球点是否随回合推进而变形。",
        "",
        "## 正手复盘重点",
        "",
        "- 准备：是否及时分腿垫步，并在来球落地前完成转肩。",
        "- 引拍：是否过晚、过大，或被来球挤压后只能用手臂补偿。",
        "- 击球点：是否稳定在身体前方，连续多拍后是否偏晚。",
        "- 发力链条：是否由下肢、髋、躯干带动，而不是单纯手臂硬打。",
        "- 随挥与恢复：击球后是否能顺畅回到准备状态。",
        "",
        "## 反手复盘重点",
        "",
        "- 准备速度：是否明显慢于正手，是否提前完成转肩。",
        "- 脚步距离：是否被挤到身体旁边，移动中是否还能保持平衡。",
        "- 身体稳定：双反是否有身体带动，避免小臂或手腕临时补偿。",
        "- 下一拍衔接：击球后身体是否失衡并影响恢复。",
        "",
        "## 球质量复盘重点",
        "",
        "- 稳定性：长 rally 中每一拍动作和出球是否相近。",
        "- 深度：人工标注每个推荐片段中的主要出球为深/中/浅。",
        "- 弧线：观察过网高度是否有容错，是否为了发力牺牲稳定性。",
        "- 移动中质量：重点看失误前 1-3 拍和长回合后半段。",
        "- 恢复能力：确认击球后 2-3 秒是否已经准备下一拍。",
        "",
        "## 下一次训练建议",
        "",
        "1. 先追求 4-6 拍稳定对拉，记录每组能稳定完成的最长拍数。",
        "2. 每次失误后只标注一个主要原因：准备慢、脚步不到位、击球点晚、随挥恢复慢。",
        "3. 对长回合第 4-10 拍做重点复盘，确认动作质量是否随疲劳或移动下降。",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
