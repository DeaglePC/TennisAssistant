from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HitEvent:
    index: int
    time_sec: float
    energy: float


@dataclass(frozen=True)
class RallySegment:
    segment_id: str
    start_sec: float
    end_sec: float
    hit_count: int
    score: float
    segment_type: str
    focus: str


@dataclass(frozen=True)
class CoachFeedback:
    feedback_id: str
    start_sec: float
    end_sec: float
    keyword: str
    text: str


@dataclass(frozen=True)
class ReviewClip:
    clip_id: str
    start_sec: float
    end_sec: float
    clip_type: str
    hit_count: int
    score: float
    focus: str
    path: str
