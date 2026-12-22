"""镜头语义。景别/运镜在此是自然语言语义，由 ir2world.cinematography 落成参数。"""

from __future__ import annotations

from pydantic import Field

from fiction2world.shared.ir.common import IRBase, TimeRange
from fiction2world.shared.ir.script.action import ActionIR
from fiction2world.shared.ir.script.dialogue import DialogueIR


class ShotIR(IRBase):
    kind: str = "shot"
    index: int = Field(default=0, ge=0)
    time_range: TimeRange = Field(default_factory=TimeRange)

    description: str = Field(default="", description="画面描述原文")
    shot_size: str | None = Field(default=None, description="特写/中景/全景 等自然语言")
    angle: str | None = Field(default=None, description="俯拍/仰拍/平视 等")
    movement: str | None = Field(default=None, description="推拉摇移 等")
    composition: str | None = None

    characters: list[str] = Field(default_factory=list, description="在场角色名")
    props: list[str] = Field(default_factory=list)
    location: str | None = Field(default=None, description="场景语义，如 '古风书房'")
    time_of_day: str | None = None
    mood: str | None = None

    actions: list[ActionIR] = Field(default_factory=list)
    dialogues: list[DialogueIR] = Field(default_factory=list)
