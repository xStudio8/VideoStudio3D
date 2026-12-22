"""对白语义。ScriptIR 层只关心谁说、说什么、什么语气。"""

from __future__ import annotations

from pydantic import Field

from fiction2world.shared.ir.common import IRBase, TimeRange


class DialogueIR(IRBase):
    kind: str = "dialogue"
    speaker: str = Field(description="叙事角色名，如 '林风'；由 ir2world 解析成 actor id")
    text: str
    emotion: str | None = None
    target: str | None = Field(default=None, description="对谁说，用于视线求解")
    time_range: TimeRange = Field(default_factory=TimeRange)
    subtitle: bool = True
    voice_style: str | None = Field(default=None, description="音色逻辑键，非引擎路径")
