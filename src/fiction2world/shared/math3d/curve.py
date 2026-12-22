"""曲线插值：Hermite / Bezier / Catmull-Rom / 缓动。

用于运镜曲线、走位路径、关键帧精简后的重采样。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from fiction2world.shared.math3d.vector import Vec, clamp, lerp


@dataclass(frozen=True)
class CubicKey:
    t: float
    v: float
    in_tan: float = 0.0
    out_tan: float = 0.0


def sample_hermite(keys: list[CubicKey], t: float) -> float:
    """三次 Hermite 插值。keys 需按 t 升序。"""
    if not keys:
        return 0.0
    if t <= keys[0].t:
        return keys[0].v
    if t >= keys[-1].t:
        return keys[-1].v
    for a, b in zip(keys, keys[1:]):
        if a.t <= t <= b.t:
            span = max(1e-9, b.t - a.t)
            s = (t - a.t) / span
            s2, s3 = s * s, s * s * s
            h00 = 2 * s3 - 3 * s2 + 1
            h10 = s3 - 2 * s2 + s
            h01 = -2 * s3 + 3 * s2
            h11 = s3 - s2
            return (h00 * a.v + h10 * a.out_tan * span
                    + h01 * b.v + h11 * b.in_tan * span)
    return keys[-1].v


def sample_bezier(keys: list[CubicKey], t: float) -> float:
    """Bezier 近似：以切线构造控制点后按 Hermite 求值（与主流 DCC 行为一致）。"""
    return sample_hermite(keys, t)


def catmull_rom(points: list[Vec], t: float, closed: bool = False) -> Vec:
    """Catmull-Rom 空间曲线。t 为归一化参数 0..1，用于走位路径。"""
    n = len(points)
    if n == 0:
        return (0.0, 0.0, 0.0)
    if n == 1:
        return points[0]
    if n == 2:
        return tuple(lerp(points[0][i], points[1][i], clamp(t)) for i in range(3))  # type: ignore[return-value]

    if closed:
        pts = [points[-1], *points, points[0], points[1]]
        seg = clamp(t) * n
    else:
        pts = [points[0], *points, points[-1]]
        seg = clamp(t) * (n - 1)
    i = int(seg)
    f = seg - i
    i = max(0, min(len(pts) - 4, i))
    p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
    f2, f3 = f * f, f * f * f
    out = []
    for k in range(3):
        m0 = (p2[k] - p0[k]) * 0.5
        m1 = (p3[k] - p1[k]) * 0.5
        out.append((2 * f3 - 3 * f2 + 1) * p1[k] + (f3 - 2 * f2 + f) * m0
                   + (-2 * f3 + 3 * f2) * p2[k] + (f3 - f2) * m1)
    return tuple(out)  # type: ignore[return-value]


def ease_in_out(t: float, power: float = 2.0) -> float:
    """平滑缓动。power=2 即 smoothstep 语义。"""
    t = clamp(t)
    return 0.5 * (2 * t) ** power if t < 0.5 else 1.0 - 0.5 * (2 * (1 - t)) ** power


def overshoot(t: float, amount: float = 1.70158) -> float:
    """回弹缓动，用于强调性运镜（如快速推镜）。"""
    t = clamp(t)
    return 1.0 + (amount + 1) * (t - 1) ** 3 + amount * (t - 1) ** 2


def approximate_arc_length(points: list[Vec]) -> list[float]:
    """返回累计弧长，用于沿路径匀速运动的参数化。"""
    if not points:
        return []
    acc = [0.0]
    for a, b in zip(points, points[1:]):
        acc.append(acc[-1] + math.sqrt(sum((b[i] - a[i]) ** 2 for i in range(3))))
    return acc
