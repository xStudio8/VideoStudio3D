"""ActorIR / PropIR —— 角色与道具。

引擎映射：
    UE      : SkeletalMeshActor / StaticMeshActor + 绑定表解析出的 /Game 路径
    Blender : 集合实例 / 链接的 .blend 对象

边界：本文件只允许出现 AssetKey（逻辑键），
      真实引擎路径在 data/binding/{ue,blender}_binding.json。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import AssetKey, IRBase, Meta, Ref, Track, Transform

MaterialOverride = Literal["keep", "PBR", "NPR", "wireframe", "unlit"]


class ActorIR(IRBase):
    name: str = ""
    """角色 / 可动实体。"""

    kind: Literal["actor"] = "actor"
    asset: AssetKey
    transform: Transform = Field(default_factory=Transform)

    # 语义槽位：由 ir2world.resolve.entity 分配，用于代词消解与站位
    role_name: str | None = Field(default=None, description="叙事角色名，如 '林风'")
    is_hero: bool = False
    scale_profile: Literal["adult_male", "adult_female", "child", "custom"] = "adult_male"

    material: MaterialOverride = "keep"
    material_params: dict[str, float | str] = Field(default_factory=dict)

    # 动画
    idle_clip: str | None = Field(default=None, description="待机动画逻辑键")
    clips: list[str] = Field(default_factory=list, description="本镜用到的动画逻辑键")
    tracks: list[Track] = Field(default_factory=list)
    gaze_target: str | None = Field(default=None, description="视线目标 actor/prop id")

    # 关系：由 context 维护，供消解与站位使用
    holding: list[str] = Field(default_factory=list, description="持有的道具 id")
    attached_to: str | None = None

    visible: bool = True
    collision: bool = True


class PropIR(IRBase):
    """道具 / 静态物。"""

    kind: Literal["prop"] = "prop"
    asset: AssetKey
    transform: Transform = Field(default_factory=Transform)
    material: MaterialOverride = "keep"
    material_params: dict[str, float | str] = Field(default_factory=dict)
    tracks: list[Track] = Field(default_factory=list)
    attached_to: str | None = Field(default=None, description="挂载目标 id")
    attach_socket: str | None = Field(default=None, description="挂载插槽逻辑名")
    visible: bool = True
    collision: bool = True


class LightRef(IRBase):
    """具名灯光引用槽。灯光实体在 WorldIR.lights，这里只做场景归属。"""

    kind: Literal["light_ref"] = "light_ref"
    ref: Ref

    model_config = {"extra": "forbid"}
    meta: Meta = Field(default_factory=Meta)
