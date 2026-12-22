"""动作语义。自然语言动作会被 ir2world 解析成动画/走位/道具操作。"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import IRBase, TimeRange

ActionKind = Literal["move", "gesture", "interact", "expression", "emote",
                     "combat", "look", "pose", "enter", "exit"]


class ActionIR(IRBase):
    kind: str = "action"
    actor: str = Field(description="叙事角色名或 '他们' 等集合指代")
    action: str = Field(description="动作描述，如 '缓步走向窗前'")
    action_kind: ActionKind = "gesture"
    target: str | None = Field(default=None, description="动作目标：角色/道具/位置语义")
    time_range: TimeRange = Field(default_factory=TimeRange)
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    duration_hint: float | None = Field(default=None, description="原文给出的时长线索，秒")
    modifiers: list[str] = Field(default_factory=list, description="缓慢/突然/用力 等修饰")
