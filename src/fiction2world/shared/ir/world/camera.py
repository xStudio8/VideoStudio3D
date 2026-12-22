"""CameraIR —— 相机。

引擎映射：
    UE      : CineCameraActor + CameraComponent（currentFocalLength / aperture / sensor）
    Blender : Camera object，lens=焦段，sensor_width，dof.aperture_fstop

关键：这里只存焦段/光圈/传感器，不存"UE 的 FOV"，
      FOV 由 fov_from_lens() 按需推导，避免两个引擎的 FOV 定义差异污染 IR。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import AssetKey, IRBase, Track, Transform, Vec3

CameraType = Literal["cinema", "still", "phone", "surveillance"]
FocusMode = Literal["manual", "auto", "pull"]


class CameraIR(IRBase):
    kind: Literal["camera"] = "camera"
    transform: Transform = Field(default_factory=Transform)

    lens_mm: float = Field(default=35.0, gt=0.0, description="焦段，毫米")
    sensor_width_mm: float = Field(default=36.0, gt=0.0, description="传感器宽度，全画幅 36")
    fstop: float = Field(default=2.8, gt=0.0, description="光圈值，越小景深越浅")
    focus_distance_m: float | None = Field(default=None, description="手动对焦距离，米")
    focus_target: str | None = Field(default=None, description="自动对焦目标 actor id")
    focus_mode: FocusMode = "auto"

    camera_type: CameraType = "cinema"
    shot_size: str | None = Field(default=None, description="景别规范英文")
    angle: str | None = Field(default=None, description="机位角规范英文")
    movement: str | None = Field(default=None, description="运镜规范英文")
    look_at: Vec3 | None = Field(default=None, description="世界坐标注视点，优先于 rotation")
    up_hint: Vec3 | None = None

    # 运镜：由 cinematography.movement 生成，适配层写成轨道
    tracks: list[Track] = Field(default_factory=list)
    asset: AssetKey | None = Field(default=None, description="需要特化相机资产时使用")

    def fov_y(self) -> float:
        """垂直 FOV（度）。适配层若需要 FOV 请用此方法，不要自行算。"""
        from fiction2world.shared.ir.units.matrix import fov_from_lens
        return fov_from_lens(self.lens_mm, self.sensor_width_mm)
