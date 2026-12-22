"""时间基换算：秒 ↔ 帧 ↔ tick。

WorldIR 内部恒为秒（float）。各引擎按自己的 fps / tick 折算。
"""

from __future__ import annotations

from dataclasses import dataclass

SECONDS_PER_TICK: float = 1.0 / 30_000_000  # UE 内部时间戳 tick（1/30 MHz）

# 编辑时间分辨率（文档口径）：1 秒 = 240 tick，24/25/30fps 均整除，无累积误差。
# 与上面的 UE 时间戳 tick 是两个概念：
#   TICK_RESOLUTION  -> IR/脚本层编辑时间粒度（tick -> frame = tick * fps / 240）
#   SECONDS_PER_TICK -> UE 引擎内部时间戳单位，仅供适配层与 UE 交互
TICK_RESOLUTION: int = 240


def ticks_to_frames(ticks: int | float, fps: float = 24.0) -> int:
    """编辑 tick -> 帧号。240 tick = 1s，故 24fps 下 10 tick = 1 帧。"""
    return round(float(ticks) * fps / TICK_RESOLUTION)


def frames_to_ticks(frames: int | float, fps: float = 24.0) -> int:
    """帧号 -> 编辑 tick（ticks_to_frames 的逆运算）。"""
    return round(float(frames) * TICK_RESOLUTION / fps)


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
