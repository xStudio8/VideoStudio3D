"""色温 → 线性 RGB。

Kelvin 到 RGB 使用 Tanner Helland 近似法，输出 sRGB 后转线性，
供 LightIR.color_temp_k 在适配层展开；WorldIR 里只存色温，不存预先算好的 RGB。
"""

from __future__ import annotations

import math

from fiction2world.shared.ir.common import Color


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def kelvin_to_srgb(kelvin: float) -> tuple[float, float, float]:
    """色温 → sRGB (0..1)。有效区间 1000K~40000K，越界会被钳制。"""
    t = max(1000.0, min(40000.0, float(kelvin))) / 100.0

    if t <= 66.0:
        r = 255.0
        g = 99.4708025861 * math.log(t) - 161.1195681661
        b = 0.0 if t <= 19.0 else 138.5177312231 * math.log(t - 10.0) - 305.0447927307
    else:
        r = 329.698727446 * (t - 60.0) ** -0.1332047592
        g = 288.1221695283 * (t - 60.0) ** -0.0755148492
        b = 255.0

    def clamp(v: float) -> float:
        return max(0.0, min(255.0, v)) / 255.0

    return (clamp(r), clamp(g), clamp(b))


def kelvin_to_linear_rgb(kelvin: float) -> Color:
    """色温 → 线性 RGB。灯光强度计算应在线性空间进行。"""
    r, g, b = kelvin_to_srgb(kelvin)
    return Color(r=_srgb_to_linear(r), g=_srgb_to_linear(g), b=_srgb_to_linear(b))


def kelvin_to_rgb565(kelvin: float) -> int:
    """色温 → RGB565。部分引擎的旧灯光通道（如可调色 LED 道具）需要整数色。"""
    r, g, b = kelvin_to_srgb(kelvin)
    return (int(r * 31) << 11) | (int(g * 63) << 5) | int(b * 31)


def temperature_to_rgb(kelvin: float):
    return kelvin_to_srgb(kelvin)
