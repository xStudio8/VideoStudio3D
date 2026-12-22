"""单位与坐标系换算。

约定（WorldIR 内部唯一标准）：
    长度  : 米 (m)
    角度  : 度 (°)，欧拉顺序 XYZ
    时间  : 秒 (s)
    颜色  : 线性 RGB 0..1
    坐标  : 右手系、Y-up（与 glTF 一致，便于 Blender 直读）

引擎差异由各适配器在写出时换算：
    UE      : ×100 转厘米；左手系 Z-up；UE 的+X −Y +Z 对应 IR 的 +X +Z +Y（详见 coords）
    Blender : ×1   保持米；右手系 Z-up；IR Y-up → Blender Z-up 需轴交换
"""

from fiction2world.shared.units.coords import (
    AxisConvention,
    IR_CONVENTION,
    BLENDER_CONVENTION,
    UE_CONVENTION,
    convert_point,
    convert_rotation,
    convert_vector,
)
from fiction2world.shared.units.color import kelvin_to_linear_rgb, kelvin_to_rgb565
from fiction2world.shared.units.length import CM_PER_METER, M_PER_CM, cm_to_m, m_to_cm
from fiction2world.shared.units.rotation import euler_xyz_to_quat, quat_to_euler_xyz, normalize_euler
from fiction2world.shared.units.timebase import TimeBase, frames_to_seconds, seconds_to_frames, ticks_to_seconds

__all__ = [
    "AxisConvention",
    "IR_CONVENTION",
    "BLENDER_CONVENTION",
    "UE_CONVENTION",
    "convert_point",
    "convert_vector",
    "convert_rotation",
    "kelvin_to_linear_rgb",
    "kelvin_to_rgb565",
    "CM_PER_METER",
    "M_PER_CM",
    "cm_to_m",
    "m_to_cm",
    "euler_xyz_to_quat",
    "quat_to_euler_xyz",
    "normalize_euler",
    "TimeBase",
    "frames_to_seconds",
    "seconds_to_frames",
    "ticks_to_seconds",
]
