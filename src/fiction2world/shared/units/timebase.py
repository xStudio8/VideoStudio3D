"""时间基换算：秒 ↔ 帧 ↔ tick。

WorldIR 内部恒为秒（float）。各引擎按自己的 fps / tick 折算。
"""

from __future__ import annotations

from dataclasses import dataclass

SECONDS_PER_TICK: float = 1.0 / 30_000_000  # UE FName tick（1/30 MHz）


@dataclass(frozen=True)
class TimeBase:
    fps: float = 24.0
    tick_rate: float = 30_000_000.0

    def to_frames(self, seconds: float) -> int:
        return round(seconds * self.fps)

    def to_seconds_from_frames(self, frames: int | float) -> float:
        return float(frames) / self.fps

    def to_ticks(self, seconds: float) -> int:
        return round(seconds * self.tick_rate)

    def to_seconds_from_ticks(self, ticks: int) -> float:
        return float(ticks) / self.tick_rate


def seconds_to_frames(seconds: float, fps: float = 24.0) -> int:
    return round(seconds * fps)


def frames_to_seconds(frames: int | float, fps: float = 24.0) -> float:
    return float(frames) / fps


def ticks_to_seconds(ticks: int, tick_rate: float = 30_000_000.0) -> float:
    return float(ticks) / tick_rate
