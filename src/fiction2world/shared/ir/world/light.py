"""LightIR —— 灯光。

引擎映射：
    UE      : DirectionalLight / PointLight / SpotLight / RectLight + LightComponent
    Blender : 同名 Light 节点；色温在 Blender 需手动转 RGB（用 units.color）

颜色约定：IR 只存 color_temp_k 与 intensity，不存引擎色值。
          intensity_lux 为物理单位（照度），适配层按各引擎的衰减模型折算。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import IRBase, Track, Transform

LightType = Literal["directional", "point", "spot", "area", "ambient"]
Falloff = Literal["inverse_square", "linear", "constant"]


class LightIR(IRBase):
    kind: Literal["light"] = "light"
    transform: Transform = Field(default_factory=Transform)

    light_type: LightType = "point"
    intensity_lux: float = Field(default=1000.0, ge=0.0, description="照度，物理单位")
    color_temp_k: float = Field(default=5600.0, gt=0.0, description="色温，开尔文")
    color_tint: tuple[float, float, float] | None = Field(
        default=None, description="色温之外的染色乘数，线性 RGB")

    range_m: float | None = Field(default=None, description="影响半径，米；None 表示无限")
    falloff: Falloff = "inverse_square"

    spot_inner_deg: float | None = None
    spot_outer_deg: float | None = None
    area_size: tuple[float, float] | None = Field(default=None, description="面积光尺寸，米")

    cast_shadow: bool = True
    shadow_softness: float = Field(default=0.5, ge=0.0, le=1.0)
    exposure_ev: float | None = Field(default=None, description="相对曝光补偿")

    # 三点布光语义标记，供 mood_lighting 与适配层做命名/分组
    role: Literal["key", "fill", "rim", "ambient", "practical"] | None = None
    tracks: list[Track] = Field(default_factory=list)
