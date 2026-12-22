"""旋转表示互换。IR 内部用欧拉角（度，XYZ 序）。"""

from __future__ import annotations

import math

from fiction2world.shared.ir.common import Rot3, Vec4


def normalize_euler(r: Rot3) -> Rot3:
    """把角度归一到 (-180, 180]，避免适配层写出跳变的关键帧。"""

    def norm(a: float) -> float:
        a = math.fmod(a, 360.0)
        if a > 180.0:
            a -= 360.0
        if a <= -180.0:
            a += 360.0
        return a

    return Rot3(pitch=norm(r.pitch), yaw=norm(r.yaw), roll=norm(r.roll))


def euler_xyz_to_quat(r: Rot3) -> Vec4:
    """XYZ 内旋欧拉角（度）→ 四元数 (x,y,z,w)。"""
    p = math.radians(r.pitch) / 2.0
    y = math.radians(r.yaw) / 2.0
    rl = math.radians(r.roll) / 2.0
    sp, cp = math.sin(p), math.cos(p)
    sy, cy = math.sin(y), math.cos(y)
    sr, cr = math.sin(rl), math.cos(rl)
    return Vec4(
        x=sp * cy * cr + cp * sy * sr,
        y=cp * sy * cr - sp * cy * sr,
        z=cp * cy * sr + sp * sy * cr,
        w=cp * cy * cr - sp * sy * sr,
    )


def quat_to_euler_xyz(q: Vec4) -> Rot3:
    """四元数 → XYZ 欧拉角（度）。UE/Blender 回读旋转时使用。"""
    x, y, z, w = q.x, q.y, q.z, q.w
    t0 = 2.0 * (w * x + y * z)
    t1 = 1.0 - 2.0 * (x * x + y * y)
    pitch = math.degrees(math.atan2(t0, t1))
    t2 = 2.0 * (w * y - z * x)
    t2 = max(-1.0, min(1.0, t2))
    yaw = math.degrees(math.asin(t2))
    t3 = 2.0 * (w * z + x * y)
    t4 = 1.0 - 2.0 * (y * y + z * z)
    roll = math.degrees(math.atan2(t3, t4))
    return Rot3(pitch=pitch, yaw=yaw, roll=roll)
