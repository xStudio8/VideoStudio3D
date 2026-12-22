"""AnimationIR —— 动画片段与混合。

引擎映射：
    UE      : AnimSequence / AnimMontage / AnimBlueprint 槽位
    Blender : Action + NLA track

clip_key 是逻辑键（如 "anim/walk_calm"），解析到引擎资产由绑定表负责。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import IRBase, Track

BlendMode = Literal["override", "additive", "layered"]
LoopMode = Literal["once", "loop", "pingpong", "hold"]


class ClipRef(IRBase):
    """目标身上的一个动画片段实例。"""

    kind: Literal["clip_ref"] = "clip_ref"
    clip_key: str = Field(description="动画逻辑键，如 anim/walk_calm")
    target: str = Field(description="目标 actor id")
    start: float = 0.0
    end: float = 0.0
    play_rate: float = 1.0
    loop: LoopMode = "once"
    blend_mode: BlendMode = "override"
    blend_in: float = 0.2
    blend_out: float = 0.2
    weight: float = 1.0
    slot: str | None = Field(default=None, description="上半身/下半身等逻辑槽位")
    start_offset: float = 0.0
