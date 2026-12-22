"""EnvironmentIR —— 环境：天空、雾、天气、时间、后处理。

引擎映射：
    UE      : SkyAtmosphere / ExponentialHeightFog / PostProcessVolume / Niagara
    Blender : World + Sky Texture(Nishita) / Volume Scatter / 粒子

RenderIR.gi 的 "realtime"|"path_trace" 是**能力档位**而非引擎开关：
    UE 的 Lumen、Blender 的 Cycles 都归到 path_trace 语义档。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import AssetKey, IRBase, Color, Track, Vec3

SkyMode = Literal["clear", "cloudy", "overcast", "storm", "night", "custom"]
Weather = Literal["none", "rain", "snow", "fog", "wind", "sandstorm"]
GIMode = Literal["realtime", "path_trace", "baked"]
ToneMapper = Literal["aces", "filmic", "neutral", "linear"]


class EnvironmentIR(IRBase):
    kind: Literal["environment"] = "environment"

    # 时间与天空
    time_of_day: float | None = Field(default=None, ge=0.0, le=24.0, description="小时，0-24")
    sun_elevation_deg: float | None = None
    sun_azimuth_deg: float | None = None
    sky_mode: SkyMode = "clear"
    sky_asset: AssetKey | None = None
    sky_tint: Color = Field(default_factory=lambda: Color(r=0.53, g=0.81, b=0.92))

    # 雾与大气
    fog_enabled: bool = False
    fog_density: float = Field(default=0.02, ge=0.0)
    fog_height_m: float = Field(default=100.0)
    fog_color: Color = Field(default_factory=lambda: Color(r=0.8, g=0.85, b=0.9))
    fog_start_m: float = 0.0
    fog_end_m: float | None = None

    # 天气
    weather: Weather = "none"
    weather_intensity: float = Field(default=0.0, ge=0.0, le=1.0)
    wind_vector: Vec3 = Field(default_factory=Vec3)
    vfx_assets: list[AssetKey] = Field(default_factory=list, description="Niagara/粒子逻辑键")

    # 后处理
    exposure_ev: float = 0.0
    tone_mapper: ToneMapper = "aces"
    white_balance_k: float = 6500.0
    saturation: float = 1.0
    contrast: float = 1.0
    bloom_intensity: float = 0.0
    vignette: float = 0.0
    dof_enabled: bool = False
    motion_blur: bool = True

    # 渲染档位（不写引擎专有名称）
    gi: GIMode = "realtime"
    max_ray_bounces: int | None = None

    # 场景布景
    dressing: list[AssetKey] = Field(default_factory=list, description="环境摆件逻辑键")
    tracks: list[Track] = Field(default_factory=list, description="天气/时间随时间变化")
