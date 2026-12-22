"""4x4 矩阵（行主序 tuple）。只实现管线必需的部分：视图/投影/TRS。"""

from __future__ import annotations

import math
from typing import Tuple

from fiction2world.shared.ir.common import Rot3, Vec3
from fiction2world.shared.math3d.vector import Vec, cross, dot, normalize, sub

Mat4 = Tuple[float, ...]
IDENTITY: Mat4 = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)


def multiply(a: Mat4, b: Mat4) -> Mat4:
    return tuple(  # type: ignore[return-value]
        sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4)) for r in range(4) for c in range(4)
    )


def translation(t: Vec) -> Mat4:
    return (1, 0, 0, t[0], 0, 1, 0, t[1], 0, 0, 1, t[2], 0, 0, 0, 1)


def scaling(s: Vec) -> Mat4:
    return (s[0], 0, 0, 0, 0, s[1], 0, 0, 0, 0, s[2], 0, 0, 0, 0, 1)


def rotation_euler_xyz(r: Rot3) -> Mat4:
    """XYZ 内旋（度）。与 units.rotation.euler_xyz_to_quat 保持同一约定。"""
    rx, ry, rz = (math.radians(v) for v in (r.pitch, r.yaw, r.roll))
    cx, sx, cy, sy, cz, sz = (math.cos(rx), math.sin(rx), math.cos(ry),
                              math.sin(ry), math.cos(rz), math.sin(rz))
    return (  # Rz * Ry * Rx
        cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx, 0,
        sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx, 0,
        -sy, cy * sx, cy * cx, 0,
        0, 0, 0, 1,
    )


def compose(t: Vec3, r: Rot3, s: Vec3) -> Mat4:
    """TRS 合成。注意顺序：Scale → Rotate → Translate。"""
    return multiply(translation(t.as_tuple()), multiply(rotation_euler_xyz(r), scaling(s.as_tuple())))


def look_at(eye: Vec, target: Vec, up: Vec = (0.0, 1.0, 0.0)) -> Mat4:
    """右手系视图矩阵（IR 约定 Y-up）。相机朝向 -Z。"""
    f = normalize(sub(target, eye))
    if dot(f, up) > 0.999:
        up = (0.0, 0.0, 1.0) if abs(up[1]) > 0.9 else (0.0, 1.0, 0.0)
    r = normalize(cross(f, up))
    u = cross(r, f)
    return (
        r[0], u[0], -f[0], 0,
        r[1], u[1], -f[1], 0,
        r[2], u[2], -f[2], 0,
        -dot(r, eye), -dot(u, eye), dot(f, eye), 1,
    )


def perspective(fov_y_deg: float, aspect: float, near: float, far: float) -> Mat4:
    """右手系透视矩阵，深度范围 [-1,1]（OpenGL/Blender 约定）。
    UE 使用 [0,1] 深度，适配层需自行改用 UE 版本。"""
    f = 1.0 / math.tan(math.radians(fov_y_deg) / 2.0)
    nf = 1.0 / (near - far)
    return (
        f / max(1e-6, aspect), 0, 0, 0,
        0, f, 0, 0,
        0, 0, (far + near) * nf, -1,
        0, 0, 2 * far * near * nf, 0,
    )


def orthographic(left: float, right: float, bottom: float, top: float,
                 near: float, far: float) -> Mat4:
    rl, tb, nf = 1.0 / (right - left), 1.0 / (top - bottom), 1.0 / (far - near)
    return (
        2 * rl, 0, 0, -(right + left) * rl,
        0, 2 * tb, 0, -(top + bottom) * tb,
        0, 0, -2 * nf, -(far + near) * nf,
        0, 0, 0, 1,
    )


def fov_from_lens(lens_mm: float, sensor_width_mm: float = 36.0) -> float:
    """焦段 → 垂直视角（度）。默认全画幅 36mm 宽。"""
    return math.degrees(2.0 * math.atan(sensor_width_mm / max(1e-6, 2.0 * lens_mm)))
