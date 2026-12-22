"""SequenceIR / WorldIR —— 顶层容器。

WorldIR 是"通用 3D 描述"，是整条管线的核心契约：
    上游：script2ir 产出 ScriptIR → ir2world 转译成 WorldIR
    下游：engines.* 只读 WorldIR，写引擎工程

硬约束（见 docs/ir_spec.md）：
    禁止出现 /Game/ 路径、Blueprint'...'、bpy.data、材质节点名、Sequencer GUID。
"""

from __future__ import annotations
from fiction2world.shared.ir.common import Track

from typing import Any, Literal

from pydantic import Field, model_validator

from fiction2world.shared.ir.common import IRBase, Meta, TimeRange
from fiction2world.shared.ir.world.actor import ActorIR, LightRef, PropIR
from fiction2world.shared.ir.world.animation import ClipRef
from fiction2world.shared.ir.world.audio import AudioIR
from fiction2world.shared.ir.world.camera import CameraIR
from fiction2world.shared.ir.world.environment import EnvironmentIR
from fiction2world.shared.ir.world.light import LightIR

WorldIRVersion = Literal["0.1"]


class SequenceIR(IRBase):
    """一个镜头/片段。对应 UE Sequencer 的 LevelSequence 或 Blender 的 Scene 分片。"""

    kind: Literal["sequence"] = "sequence"
    time_range: TimeRange = Field(default_factory=TimeRange)
    shot_index: int = Field(default=0, ge=0)

    # 镜头语言语义（由 cinematography 填充，供适配层做命名与预设匹配）
    shot_size: str | None = Field(default=None, description="ECU/CU/MCU/MS/FS/LS/ELS")
    camera_angle: str | None = Field(default=None, description="eye/low/high/dutch/over_shoulder")
    camera_move: str | None = Field(default=None, description="static/pan/tilt/dolly/truck/crane/orbit/handheld")

    cameras: list[CameraIR] = Field(default_factory=list)
    active_camera: str | None = None
    actors: list[ActorIR] = Field(default_factory=list)
    props: list[PropIR] = Field(default_factory=list)
    lights: list[LightIR] = Field(default_factory=list)
    light_refs: list[LightRef] = Field(default_factory=list)
    clips: list[ClipRef] = Field(default_factory=list)
    audios: list[AudioIR] = Field(default_factory=list)
    environment: EnvironmentIR | None = None

    tracks: list[Track] = Field(default_factory=list)
    name: str | None = None
    fps: float = 24.0
    resolution: tuple[int, int] = (1920, 1080)

    @model_validator(mode="after")
    def _check_active_camera(self) -> "SequenceIR":
        if self.active_camera and self.cameras and \
                not any(c.id == self.active_camera for c in self.cameras):
            raise ValueError(f"active_camera={self.active_camera!r} 不在 cameras 中")
        return self


class WorldIR(IRBase):
    """顶层通用 3D 描述。引擎适配器只消费这个对象。"""

    ir_version: WorldIRVersion = "0.1"
    title: str = ""
    fps: float = 24.0
    length_unit: Literal["m"] = "m"

    sequences: list[SequenceIR] = Field(default_factory=list)

    # 跨镜共享实体：角色/道具/灯光在多个镜头复用同一 id
    actors: list[ActorIR] = Field(default_factory=list)
    props: list[PropIR] = Field(default_factory=list)
    lights: list[LightIR] = Field(default_factory=list)
    cameras: list[CameraIR] = Field(default_factory=list)
    environment: EnvironmentIR = Field(default_factory=EnvironmentIR)

    # 全局动画与音频
    clips: list[ClipRef] = Field(default_factory=list)
    audios: list[AudioIR] = Field(default_factory=list)

    # 引擎提示（非路径、非句柄，只表达意图）
    render_hints: dict[str, Any] = Field(
        default_factory=dict,
        description='如 {"gi":"path_trace","samples":256}，禁止写入引擎专有对象路径')

    # ---- 便利查询 ----
    def all_sequences(self) -> list[SequenceIR]:
        return sorted(self.sequences, key=lambda s: s.time_range.start)

    def find_actor(self, actor_id: str) -> ActorIR | None:
        for a in self.actors:
            if a.id == actor_id:
                return a
        for s in self.sequences:
            for a in s.actors:
                if a.id == actor_id:
                    return a
        return None

    def total_duration(self) -> float:
        if not self.sequences:
            return 0.0
        return max(s.time_range.end for s in self.sequences)

    def validate_refs(self) -> list[str]:
        """返回悬空引用列表。适配层调用前应为空。"""
        problems: list[str] = []
        known = {a.id for a in self.actors} | {p.id for p in self.props}
        for s in self.sequences:
            known |= {a.id for a in s.actors} | {p.id for p in s.props}
            for c in s.cameras:
                if c.focus_target and c.focus_target not in known:
                    problems.append(f"sequence[{s.id}] camera.focus_target 悬空: {c.focus_target}")
            for a in s.actors + s.props:
                if a.attached_to and a.attached_to not in known:
                    problems.append(f"entity[{a.id}].attached_to 悬空: {a.attached_to}")
            if s.active_camera and s.cameras and \
                    not any(c.id == s.active_camera for c in s.cameras):
                problems.append(f"sequence[{s.id}].active_camera 悬空: {s.active_camera}")
        return problems
