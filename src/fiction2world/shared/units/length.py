"""长度单位换算。WorldIR 内部恒为米。"""

from __future__ import annotations

CM_PER_METER: float = 100.0
M_PER_CM: float = 0.01
MM_PER_METER: float = 1000.0
INCH_PER_METER: float = 39.3701
FOOT_PER_METER: float = 3.28084
BLENDER_UNIT_SCALE: float = 1.0  # Blender 场景单位设为米时


def m_to_cm(v: float) -> float:
    """米 → 厘米。UE 使用厘米，所有位置/尺度写入 UE 前必须过这里。"""
    return v * CM_PER_METER


def cm_to_m(v: float) -> float:
    """厘米 → 米。从 UE 回读数据时使用。"""
    return v * M_PER_CM


def m_to_mm(v: float) -> float:
    return v * MM_PER_METER


def ensure_meters(v: float, src_unit: str) -> float:
    """按来源单位归一到米。"""
    table = {"m": 1.0, "cm": M_PER_CM, "mm": 0.001, "km": 1000.0,
             "inch": 1.0 / INCH_PER_METER, "ft": 1.0 / FOOT_PER_METER}
    if src_unit not in table:
        raise KeyError(f"未知长度单位: {src_unit}，可选 {list(table)}")
    return v * table[src_unit]
