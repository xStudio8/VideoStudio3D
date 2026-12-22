"""四元数。仅提供 slerp，供动画混合与相机插值使用。"""

from __future__ import annotations

import math

from fiction2world.shared.ir.common import Vec4


def _dot(a: Vec4, b: Vec4) -> float:
    return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w


def slerp(a: Vec4, b: Vec4, t: float) -> Vec4:
    """球面线性插值。自动取最短弧（q 与 -q 等价）。"""
    if t <= 0.0:
        return Vec4(x=a.x, y=a.y, z=a.z, w=a.w)
    if t >= 1.0:
        return Vec4(x=b.x, y=b.y, z=b.z, w=b.w)

    cos = _dot(a, b)
    bx, by, bz, bw = b.x, b.y, b.z, b.w
    if cos < 0.0:
        cos = -cos
        bx, by, bz, bw = -bx, -by, -bz, -bw

    if cos > 0.9995:
        # 角度过小，退化为归一化线性插值，避免除零
        kx, ky, kz, kw = (a.x + t * (bx - a.x)), (a.y + t * (by - a.y)), \
            (a.z + t * (bz - a.z)), (a.w + t * (bw - a.w))
        n = math.sqrt(kx * kx + ky * ky + kz * kz + kw * kw) or 1.0
        return Vec4(x=kx / n, y=ky / n, z=kz / n, w=kw / n)

    theta = math.acos(max(-1.0, min(1.0, cos)))
    s = math.sin(theta)
    wa = math.sin((1.0 - t) * theta) / s
    wb = math.sin(t * theta) / s
    return Vec4(x=a.x * wa + bx * wb, y=a.y * wa + by * wb,
                z=a.z * wa + bz * wb, w=a.w * wa + bw * wb)
