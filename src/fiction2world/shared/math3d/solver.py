"""约束求解：朝向、两骨 IK。用于站位/朝向/视线求解，不依赖引擎。"""

from __future__ import annotations

import math

from fiction2world.shared.math3d.vector import Vec, cross, dot, length, normalize, sub


def solve_look_at(from_pos: Vec, to_pos: Vec) -> tuple[float, float]:
    """求从 from 看向 to 的 (yaw, pitch)，单位度，IR 约定（Y-up，右手系）。

    返回 (yaw, pitch)：yaw 绕 Y 轴，pitch 绕 X 轴。
    """
    d = normalize(sub(to_pos, from_pos))
    yaw = math.degrees(math.atan2(d[0], d[2]))
    horiz = math.sqrt(d[0] * d[0] + d[2] * d[2])
    pitch = math.degrees(math.atan2(d[1], horiz)) if horiz > 1e-9 else (90.0 if d[1] > 0 else -90.0)
    return yaw, pitch


def solve_ik_2bone(root: Vec, mid: Vec, end: Vec, target: Vec,
                   l1: float, l2: float) -> tuple[Vec, Vec]:
    """两骨 IK（余弦定理）。返回新的 (mid, end) 位置。root 固定。

    目标超出可达范围时按最大伸展方向钳制，保证不产生 NaN。
    """
    to_target = sub(target, root)
    dist = length(to_target)
    max_reach = l1 + l2
    min_reach = abs(l1 - l2)
    if dist < 1e-9:
        return mid, end
    if dist > max_reach:
        target = (root[0] + to_target[0] / dist * max_reach,
                  root[1] + to_target[1] / dist * max_reach,
                  root[2] + to_target[2] / dist * max_reach)
        dist = max_reach
    dist = max(dist, min_reach + 1e-6)

    # 平面法线：沿用当前弯曲平面，退化时取任意正交方向
    plane_n = cross(sub(mid, root), sub(end, mid))
    if length(plane_n) < 1e-6:
        axis = normalize(to_target)
        plane_n = cross(axis, (axis[1], axis[2], axis[0]))
    plane_n = normalize(plane_n)

    cos_a = (l1 * l1 + dist * dist - l2 * l2) / (2.0 * l1 * dist)
    cos_a = max(-1.0, min(1.0, cos_a))
    a = math.acos(cos_a)
    dir_t = normalize(sub(target, root))
    new_mid = (root[0] + dir_t[0] * l1 * math.cos(a) + plane_n[0] * l1 * math.sin(a),
               root[1] + dir_t[1] * l1 * math.cos(a) + plane_n[1] * l1 * math.sin(a),
               root[2] + dir_t[2] * l1 * math.cos(a) + plane_n[2] * l1 * math.sin(a))
    return new_mid, target


def point_to_segment(p: Vec, a: Vec, b: Vec) -> tuple[float, Vec]:
    """点到线段的最近距离与最近点。走位避障与站位检测用。"""
    ab = sub(b, a)
    denom = dot(ab, ab)
    t = 0.0 if denom < 1e-9 else dot(sub(p, a), ab) / denom
    t = max(0.0, min(1.0, t))
    closest = (a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t)
    return length(sub(p, closest)), closest
