"""坐标系约定与转换。

为什么这块最容易出 bug：
    世界坐标的"轴交换"必须同时处理 位置 / 向量 / 旋转 / 缩放，
    且旋转在轴交换后会变手性（左手↔右手），需要对角度取反补偿。

IR 内部：右手系、Y-up、X 正向前（glTF 风格）
UE     ：左手系、Z-up、X 正向前、Y 向右
Blender：右手系、Z-up、X 正向前、Y 向左（等价于 IR 绕 X 转 -90°）

转换表（IR → UE）：
    IR(x, y, z) -> UE(x, z, y)      长度再 ×100
    IR 的 +Y(up) -> UE 的 +Z(up) ✓
    因为手性变化，pitch/yaw 需要符号修正（见 convert_rotation）

转换表（IR → Blender）：
    IR(x, y, z) -> Blender(x, -z, y)   长度 ×1
    手性不变（都是右手系），仅需轴交换
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fiction2world.shared.ir.common import Rot3, Vec3

Handedness = Literal["left", "right"]


@dataclass(frozen=True)
class AxisConvention:
    name: str
    up_axis: str  # "X" | "Y" | "Z"
    handedness: Handedness
    length_unit: str  # "m" | "cm"
    forward_axis: str = "X"


IR_CONVENTION = AxisConvention("IR", "Y", "right", "m", "X")
UE_CONVENTION = AxisConvention("UE", "Z", "left", "cm", "X")
BLENDER_CONVENTION = AxisConvention("Blender", "Z", "right", "m", "X")

# IR -> 目标引擎的轴映射：(i, j, k) 表示 目标分量依次取 IR 的第 i/j/k 个分量（0基）
# UE: (x,y,z) <- (IR.x, IR.z, IR.y)
_IR_TO_UE_AXES = (0, 2, 1)
# Blender: (x,y,z) <- (IR.x, -IR.z, IR.y)
_IR_TO_BLENDER_AXES = (0, 2, 1)
_IR_TO_BLENDER_SIGN = (1.0, -1.0, 1.0)

_CONVENTIONS = {"IR": IR_CONVENTION, "UE": UE_CONVENTION, "Blender": BLENDER_CONVENTION}


def _norm(n):
    return {"ue": "UE", "ir": "IR", "blender": "Blender"}.get(n.lower(), n)


def _get(name):
    name = _norm(name)
    if name not in _CONVENTIONS:
        raise KeyError(f"未知坐标系: {name}，可选 {list(_CONVENTIONS)}")
    return _CONVENTIONS[name]


def _as_vec3(v: Vec3 | tuple[float, float, float]) -> tuple[float, float, float]:
    return v.as_tuple() if isinstance(v, Vec3) else v


# --------------------------------------------------------------------------
# 长度缩放
# --------------------------------------------------------------------------


def _length_scale(src: AxisConvention, dst: AxisConvention) -> float:
    """米/厘米互换。IR 与 Blender 都是米，UE 是厘米。"""
    to_m = 1.0 if src.length_unit == "m" else 0.01
    to_dst = 1.0 if dst.length_unit == "m" else 100.0
    return to_m * to_dst


# --------------------------------------------------------------------------
# 位置 / 向量
# --------------------------------------------------------------------------


def convert_point(
    v: Vec3 | tuple[float, float, float],
    src: str = "IR", dst: str = "UE",
    scale_length: bool = True,
) -> Vec3:
    """转换位置。位置需要长度缩放；方向向量请用 convert_vector。"""
    x, y, z = _as_vec3(v)
    if _norm(src) == _norm(dst):
        return Vec3(x=x, y=y, z=z)
    k = _length_scale(_get(src), _get(dst)) if scale_length else 1.0
    src, dst = _norm(src), _norm(dst)
    axes, signs = _axes(src, dst)
    raw = (x, y, z)
    return Vec3(
        x=raw[axes[0]] * signs[0] * k,
        y=raw[axes[1]] * signs[1] * k,
        z=raw[axes[2]] * signs[2] * k,
    )


def convert_vector(
    v: Vec3 | tuple[float, float, float],
    src: str = "IR", dst: str = "UE",
) -> Vec3:
    """转换方向向量（法线/速度/前向）。不做长度缩放，只做轴交换与符号。"""
    return convert_point(v, src, dst, scale_length=False)


def _axes(src: str, dst: str) -> tuple[tuple[int, int, int], tuple[float, float, float]]:
    """返回 (轴索引映射, 符号)。当前只实现 IR↔UE / IR↔Blender，其余经 IR 中转。"""
    if src == dst:
        return ((0, 1, 2), (1.0, 1.0, 1.0))
    src, dst = _norm(src), _norm(dst)
    if src == "IR" and dst == "UE":
        return (_IR_TO_UE_AXES, (1.0, 1.0, 1.0))
    if src == "UE" and dst == "IR":
        return (_IR_TO_UE_AXES, (1.0, 1.0, 1.0))
    if src == "IR" and dst == "Blender":
        return (_IR_TO_BLENDER_AXES, _IR_TO_BLENDER_SIGN)
    if src == "Blender" and dst == "IR":
        return ((0, 2, 1), (1.0, 1.0, -1.0))
    src, dst = _norm(src), _norm(dst)
    if src == dst:
        return ((0, 1, 2), (1.0, 1.0, 1.0))
    # 兜底：经 IR 中转
    a1, s1 = _axes(src, "IR")
    a2, s2 = _axes("IR", dst)
    axes = tuple(a2[i] for i in a1)
    signs = tuple(s1[i] * s2[a1[i]] for i in range(3))
    return axes, signs  # type: ignore[return-value]


# --------------------------------------------------------------------------
# 旋转
# --------------------------------------------------------------------------


def convert_rotation(r: Rot3, src: str = "IR", dst: str = "UE") -> Rot3:
    """转换欧拉角（度）。

    轴交换后手性变化时，绕被交换轴的角度需要取反。
    IR(右手,Y-up) -> UE(左手,Z-up)：Y↔Z 交换导致 pitch/yaw 符号翻转。
    """
    src_n, dst_n = _norm(src), _norm(dst)
    if src_n == dst_n:
        return Rot3(pitch=r.pitch, yaw=r.yaw, roll=r.roll)

    p, y, rl = r.pitch, r.yaw, r.roll

    if src == "IR" and dst == "UE":
        # IR: pitch绕X, yaw绕Y(up), roll绕Z
        # UE: pitch绕Y, yaw绕Z(up), roll绕X  —— 左手系，yaw 取反
        return Rot3(pitch=-p, yaw=-y, roll=rl)
    if src == "UE" and dst == "IR":
        return Rot3(pitch=-p, yaw=-y, roll=rl)
    if src == "IR" and dst == "Blender":
        # 同为右手系，仅 Y-up -> Z-up，等价于绕 X 旋转 +90°
        return Rot3(pitch=p, yaw=-rl, roll=y)
    if src == "Blender" and dst == "IR":
        return Rot3(pitch=p, yaw=rl, roll=-y)

    # 兜底：经 IR 中转
    mid = convert_rotation(r, src, "IR")
    return convert_rotation(mid, "IR", dst)
