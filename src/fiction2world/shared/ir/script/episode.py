"""EpisodeIR / ScriptIR —— ScriptIR 顶层容器。"""

from __future__ import annotations

from pydantic import Field, model_validator

from fiction2world.shared.ir.common import IRBase, Meta
from fiction2world.shared.ir.script.shot import ShotIR


class EpisodeIR(IRBase):
    kind: str = "episode"
    index: int = Field(default=1, ge=1)
    title: str = ""
    shots: list[ShotIR] = Field(default_factory=list)
    location: str | None = None
    time_of_day: str | None = None
    characters: list[str] = Field(default_factory=list)


class ScriptIR(IRBase):
    """ScriptIR：小说/AI JSON 解析后的叙事中间态。不含任何 3D 引擎信息。"""

    script_version: str = "0.1"
    title: str = ""
    meta: Meta = Field(default_factory=Meta)
    characters: dict[str, dict] = Field(
        default_factory=dict, description="角色名 → {gender, age, role, appearance}")
    locations: dict[str, dict] = Field(
        default_factory=dict, description="场景语义名 → {style, interior, tags}")
    episodes: list[EpisodeIR] = Field(default_factory=list)

    @model_validator(mode="after")
    def _sort_shots(self) -> "ScriptIR":
        for ep in self.episodes:
            ep.shots = sorted(ep.shots, key=lambda s: s.index)
        return self

    def total_shots(self) -> int:
        return sum(len(ep.shots) for ep in self.episodes)
