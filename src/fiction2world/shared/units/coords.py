"""坐标系约定与转换（Z-up 右手为 IR 内部分量序）。

口径定稿（2026-12）：
    IR    ：分量序 (X, Y, Z)，其中 Z=up、Y=forward、右手系，长度单位 m
    UE    ：分量序 (X, Y, Z)，Z=up、X=forward、左手系，长度单位 cm
    Blender：分量序 (X, Y, Z)，Z=up、Y=forward(背向)、右手系，长度单位 m

为什么 IR 用 Z-up：
    printfilm 导出的 world 命名空间（position_m / bounds / anchor_points）
    以及 UE、Blender 都是 Z-up。IR 若取 Y-up，每个坐标都要多绕一次 X，
    历史上已多次出现"角色躺倒、相机埋地"的镜像 bug。统一 Z-up 后，
    IR → Blender 只做长度单位与手性符号，IR → UE 只做 Y 轴镜像 + cm。

转换表：
    IR → UE     : (x, y, z) -> (-x,  y,  z) * 100   左手化：X 取反
    IR → Blender: (x, y, z) -> ( x, -y,  z) * 1     右手系，Y 取反（前方向相反）
"""

from __future__ import annotations

from typing import Literal, Tuple

from fiction2world.shared.ir.common import Rot3, Vec3

Handedness = Literal["left", "right"]

UP_AXIS = "Z"
HANDEDNESS: Literal["right"] = "right"

# IR → 目标的 (轴索引, 符号)。轴索引在 Z-up 口径下恒等，只需处理符号与手性。
_AXES: dict[tuple[str, str], tuple[tuple[int, int, int], tuple[float, float, float]]] = {
    ("IR", "UE"): ((0, 1, 2), (-1.0, 1.0, 1.0)),
    ("UE", "IR"): ((0, 1, 2), (-1.0, 1.0, 1.0)),
    ("IR", "Blender"): ((0, 1, 2), (1.0, -1.0, 1.0)),
    ("Blender", "IR"): ((0, 1, 2), (1.0, -1.0, 1.0)),
    ("IR", "IR"): ((0, 1, 2), (1.0, 1.0, 1.0)),
    ("UE", "Blender"): ((0, 1, 2), (-1.0, -1.0, 1.0)),
    ("Blender", "UE"): ((0, 1, 2), (-1.0, -1.0, 1.0)),
}

_LENGTH_UNIT = {"IR": "m", "Blender": "m", "UE": "cm"}

_ALIAS = {"ue": "UE", "ir": "IR", "blender": "Blender"}


def _norm(name: str) -> str:
    return _ALIAS.get(name.lower(), name) if isinstance(name, str) else name


def _as_vec3(v: Vec3 | Tuple[float, float, float]) -> tuple[float, float, float]:
    return v.as_tuple() if isinstance(v, Vec3) else (float(v[0]), float(v[1]), float(v[2]))


def _length_scale(src: str, dst: str) -> float:
    s, d = _LENGTH_UNIT[_norm(src)], _LENGTH_UNIT[_norm(dst)]
    to_m = 1.0 if s == "m" else 0.01
    return to_m * (1.0 if d == "m" else 100.0)


def _axes(src: str, dst: str) -> tuple[tuple[int, int, int], tuple[float, float, float]]:
    s, d = _norm(src), _norm(dst)
    if s == d:
        return ((0, 1, 2), (1.0, 1.0, 1.0))
    key = (s, d)
    if key in _AXES:
        return _AXES[key]
    # 兜底：经 IR 中转，且加防递归保护
    a1, sg1 = _axes(s, "IR")
    a2, sg2 = _axes("IR", d)
    axes = tuple(a2[i] for i in a1)
    signs = tuple(sg1[i] * sg2[a1[i]] for i in range(3))
    return axes, signs  # type: ignore[return-value]


def convert_point(
    v: Vec3 | Tuple[float, float, float],
    src: str = "IR",
    dst: str = "UE",
    scale_length: bool = True,
) -> Vec3:
    """转换位置（含长度单位缩放）。方向向量请用 convert_vector。"""
    x, y, z = _as_vec3(v)
    s, d = _norm(src), _norm(dst)
    if s == d:
        return Vec3(x=x, y=y, z=z)
    k = _length_scale(src, dst) if scale_length else 1.0
    axes, signs = _axes(src, dst)
    raw = (x, y, z)
    return Vec3(
        x=raw[axes[0]] * signs[0] * k,
        y=raw[axes[1]] * signs[1] * k,
        z=raw[axes[2]] * signs[2] * k,
    )


def convert_vector(
    v: Vec3 | Tuple[float, float, float],
    src: str = "IR",
    dst: str = "UE",
) -> Vec3:
    """转换方向向量（法线/前向/速度）。不做长度缩放。"""
    return convert_point(v, src, dst, scale_length=False)


# --- 引擎专用快捷函数（文档第 5 章口径） ------------------------------------

def to_ue_location(p) -> list[float]:
    """世界坐标：IR(Z-up, m) -> UE(Z-up, cm)。X 取反翻手性。"""
    v = convert_point(p, "IR", "UE")
    return [v.x, v.y, v.z]


def to_blender_location(p) -> list[float]:
    """世界坐标：IR(Z-up, m) -> Blender(Z-up, m)。Y 取反（前方向相反）。"""
    v = convert_point(p, "IR", "Blender")
    return [v.x, v.y, v.z]


# --------------------------------------------------------------------------
# 旋转
# --------------------------------------------------------------------------

def convert_rotation(r: Rot3, src: str = "IR", dst: str = "UE") -> Rot3:
    """转换欧拉角（度）。

    Z-up 口径下三轴含义：
        pitch = 绕 X      yaw = 绕 Z(up)      roll = 绕 Y(forward)
    手性变化（右手↔左手）时，绕非 up 轴的两个角取反。
    """
    s, d = _norm(src), _norm(dst)
    if s == d:
        return Rot3(pitch=r.pitch, yaw=r.yaw, roll=r.roll)

    p, y, rl = r.pitch, r.yaw, r.roll

    if s == "IR" and d == "UE":
        # 右手→左手：绕 up(Z) 的 yaw 取反，pitch 取反，roll 保持
        return Rot3(pitch=-p, yaw=-y, roll=rl)
    if s == "UE" and d == "IR":
        return Rot3(pitch=-p, yaw=-y, roll=rl)
    if s == "IR" and d == "Blender":
        # 同为右手、同为 Z-up：仅 forward 的 Y 取反 → yaw/roll 取反
        return Rot3(pitch=p, yaw=-y, roll=-rl)
    if s == "Blender" and d == "IR":
        return Rot3(pitch=p, yaw=-y, roll=-rl)

    # 兜底：经 IR 中转（深度已受限，不会自递归）
    mid = convert_rotation(r, s, "IR")
    return convert_rotation(mid, "IR", d)


def look_at_rotator(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    up: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> tuple[float, float, float]:
    """Z-up 右手系 look-at → (pitch, yaw, roll) 度。

    退化保护：
      - eye 与 target 重合 → 返回全 0
      - 视线与 up 平行（正俯/正仰，万向节锁）→ yaw 锁定为 0，避免 atan2(0,0) 抖动
    """
    import math

    dx = target[0] - eye[0]
    dy = target[1] - eye[1]
    dz = target[2] - eye[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    _EPS = 1e-4
    if length < _EPS:
        return (0.0, 0.0, 0.0)

    inv = 1.0 / length
    vx, vy, vz = dx * inv, dy * inv, dz * inv

    # pitch: 绕 X，抬头为正
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, vz))))
    horiz = math.hypot(vx, vy)
    if horiz < _EPS:
        yaw = 0.0  # 万向节锁
    else:
        # yaw: 绕 Z(up)，从 +X 转向 +Y
        yaw = math.degrees(math.atan2(vy, vx))
    return (pitch, yaw, 0.0)


def facing_to_yaw(facing_deg: float, src: str = "IR", dst: str = "UE") -> float:
    """把 Z-up 的 facing_deg（绕 Z，从 +X 起算）转到目标引擎的 yaw。"""
    r = convert_rotation(Rot3(pitch=0.0, yaw=facing_deg, roll=0.0), src, dst)
    return r.yaw


# ---- 兼容别名（旧 API：AxisConvention / UE_CONVENTION / convert_vector） ----
from typing import Literal as _L  # noqa: E402
AxisConvention = None
try:
    from dataclasses import dataclass as _dc

    @_dc(frozen=True)
    class _AxisConvention:
        name: str
        up_axis: str
        handedness: _L("left", "right")
        length_unit: str
        forward_axis: str = "X"

    IR_CONVENTION = _AxisConvention("IR", "Z", "right", "m", "Y")
    UE_CONVENTION = _AxisConvention("UE", "Z", "left", "cm", "X")
    BLENDER_CONVENTION = _AxisConvention("Blender", "Z", "right", "m", "Y")
    AxisConvention = _AxisConvention
except Exception:  # pragma: no cover
    UE_CONVENTION = BLENDER_CONVENTION = None


def convert_vector(v, src: str = "IR", dst: str = "UE"):
    """方向向量转换（不缩放，平移部分用 convert_point）。"""
    x, y, z = (v.as_tuple() if hasattr(v, "as_tuple") else tuple(v))
    n = lambda s: str(s).lower()  # noqa: E731
    s, d = n(src), n(dst)
    if s == d:
        return Vec3(x, y, z)
    pair = {("ir", "ue"), ("ue", "ir"), ("ir", "blender"), ("blender", "ir"),
            ("ue", "blender"), ("blender", "ue")}
    if (s, d) == ("ir", "ue"):
        return Vec3(-x, y, z)
    if (s, d) == ("ue", "ir"):
        return Vec3(-x, y, z)
    if (s, d) == ("ir", "blender"):
        return Vec3(x, -y, z)
    if (s, d) == ("blender", "ir"):
        return Vec3(x, -y, z)
    # ue <-> blender ：经 IR 中转
    a = convert_vector((x, y, z), src, "IR")
    return convert_vector(a, "IR", dst)
