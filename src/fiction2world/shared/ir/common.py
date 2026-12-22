"""IR 公共基础类型。

设计约束：本文件属于 shared 内核，**零引擎依赖**，只允许依赖标准库与 pydantic。
任何 /Game/ 路径、bpy.* 、Sequencer GUID 都不允许出现在这里。
"""

from __future__ import annotations

import re
import uuid

_rot3_lock = {"active": False}
from enum import Enum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T")

# --------------------------------------------------------------------------
# ID
# --------------------------------------------------------------------------

_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,63}$")


def new_id(prefix: str) -> str:
    """生成带语义前缀的稳定 ID，例如 new_id("actor") -> actor_3f2a91c8。"""
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


class Ref(BaseModel):
    """对另一个 IR 实体的引用。只引用逻辑 ID，绝不引用引擎句柄。"""

    id: str
    kind: str = Field(default="actor", description="actor/prop/camera/light/track...")

    @field_validator("id")
    @classmethod
    def _check(cls, v: str) -> str:
        if not _ID_RE.match(v):
            raise ValueError(f"非法 ID: {v!r}，需匹配 {_ID_RE.pattern}")
        return v


# --------------------------------------------------------------------------
# Tag / 元数据
# --------------------------------------------------------------------------


class Tag(str, Enum):
    """语义标签。用于预设匹配与资产绑定，不带引擎信息。"""

    HERO = "hero"
    NPC = "npc"
    PROP = "prop"
    INTERIOR = "interior"
    EXTERIOR = "exterior"
    DAY = "day"
    NIGHT = "night"
    COMBAT = "combat"
    DIALOGUE = "dialogue"
    EMOTIONAL = "emotional"
    ACTION = "action"


class Meta(BaseModel):
    """IR 元数据。source_ref 用于回指小说原文，便于追溯。"""

    name: str = ""
    source_ref: str | None = Field(default=None, description="原文定位，如 ch1/ep1/shot12")
    tags: list[str] = Field(default_factory=list)
    notes: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


# --------------------------------------------------------------------------
# 数值类型
# --------------------------------------------------------------------------


class Vec2(BaseModel):
    x: float = 0.0
    y: float = 0.0


class Vec3(BaseModel):
    model_config = ConfigDict(extra="forbid")
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __init__(self, x=0.0, y=0.0, z=0.0, **kw):
        if kw:
            super().__init__(**kw)
        elif isinstance(x, (tuple, list)) and len(x) == 3:
            super().__init__(x=x[0], y=x[1], z=x[2])
        else:
            super().__init__(x=x, y=y, z=z)

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


class Vec4(BaseModel):
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 0.0


class Rot3(BaseModel):
    """欧拉角，**单位恒为度**，顺序恒为 XYZ（引擎适配层负责转序）。"""

    pitch: float = 0.0
    yaw: float = 0.0
    roll: float = 0.0


    def __init__(self, pitch=0.0, yaw=0.0, roll=0.0, **kw):
        if _rot3_lock["active"]:
            object.__setattr__(self, "__dict__", {"pitch": 0.0, "yaw": 0.0, "roll": 0.0})
            return
        if kw and not isinstance(pitch, (int, float)):
            pitch = kw.get("pitch", 0.0); yaw = kw.get("yaw", 0.0); roll = kw.get("roll", 0.0)
        if isinstance(pitch, (list, tuple)):
            seq = list(pitch) + [0.0, 0.0, 0.0]
            pitch, yaw, roll = seq[0], seq[1], seq[2]
        _rot3_lock["active"] = True
        try:
            super().__init__(pitch=pitch, yaw=yaw, roll=roll)
        finally:
            _rot3_lock["active"] = False


    @property
    def x(self): return self.pitch   # 兼容：旧代码把 Rot3 当 xyz 用
    @property
    def y(self): return self.yaw
    @property
    def z(self): return self.roll


class Transform(BaseModel):
    """变换。length_unit 显式标注，默认米（UE 适配器会 ×100 转厘米）。"""

    location: Vec3 = Field(default_factory=Vec3)
    rotation: Rot3 = Field(default_factory=Rot3)
    scale: Vec3 = Field(default_factory=lambda: Vec3(1.0, 1.0, 1.0))


class Color(BaseModel):
    """线性 RGB，取值范围 0..1。色温请用 LightIR.color_temp_k，不要预先转 RGB。"""

    r: float = 1.0
    g: float = 1.0
    b: float = 1.0

    @field_validator("r", "g", "b")
    @classmethod
    def _clamp(cls, v: float) -> float:
        return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


# --------------------------------------------------------------------------
# 时间
# --------------------------------------------------------------------------

DEFAULT_FPS: float = 24.0


class TimeRange(BaseModel):
    """时间区间，**单位恒为秒**（浮点）。适配层按 fps 折算成帧号。"""

    start: float = 0.0
    end: float = 0.0

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def overlaps(self, other: "TimeRange") -> bool:
        return self.start < other.end and other.start < self.end

    def to_frames(self, fps: float = DEFAULT_FPS) -> tuple[int, int]:
        return (round(self.start * fps), round(self.end * fps))


# --------------------------------------------------------------------------
# 曲线 / 关键帧
# --------------------------------------------------------------------------

Interpolation = str  # "linear" | "bezier" | "step" | "hermite"


class Keyframe(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    """关键帧。value 支持标量或 Vec3，由 Track.value_type 声明。"""

    time: float
    value: float | Vec3
    interp: Interpolation = "bezier"
    in_tangent: Vec3 | None = None
    out_tangent: Vec3 | None = None


class Track(BaseModel):
    """通用动画轨道。这是 Sequencer Track / F-Curve 的统一抽象。

    target 形如 "actor_001.location.x" 或 "cam_001.lens_mm"，用点号路径寻址，
    不出现任何引擎专有属性名。
    """

    id: str = Field(default_factory=lambda: new_id("track"))
    target: str
    value_type: str = Field(default="float", description="float | vec3 | bool | color")
    keyframes: list[Keyframe] = Field(default_factory=list)
    pre_extrap: str = Field(default="constant", description="constant | linear | cycle")
    post_extrap: str = Field(default="constant")

    def sorted_keys(self) -> list[Keyframe]:
        return sorted(self.keyframes, key=lambda k: k.time)

    def is_empty(self) -> bool:
        return not self.keyframes


class Curve(BaseModel):
    """具名曲线，可被多个 Track 复用（如统一的缓动曲线）。"""

    id: str = Field(default_factory=lambda: new_id("curve"))
    name: str = ""
    points: list[Keyframe] = Field(default_factory=list)

    def sample(self, t: float) -> float:
        """线性采样。适配层需要更高质量插值时应自行实现，这里只给兜底。"""
        pts = sorted(self.points, key=lambda k: k.time)
        if not pts:
            return 0.0
        if t <= pts[0].time:
            return float(pts[0].value) if isinstance(pts[0].value, (int, float)) else 0.0
        if t >= pts[-1].time:
            return float(pts[-1].value) if isinstance(pts[-1].value, (int, float)) else 0.0
        for a, b in zip(pts, pts[1:]):
            if a.time <= t <= b.time:
                va = float(a.value) if isinstance(a.value, (int, float)) else 0.0
                vb = float(b.value) if isinstance(b.value, (int, float)) else 0.0
                span = max(1e-9, b.time - a.time)
                return va + (vb - va) * ((t - a.time) / span)
        return 0.0


# --------------------------------------------------------------------------
# 资产逻辑键（关键的引擎无关边界）
# --------------------------------------------------------------------------


class AssetKey(BaseModel):
    """逻辑资产键。WorldIR 里只允许出现这种东西，禁止写引擎路径。

    例：AssetKey(kind="character", name="hero", variant="PBR")
    绑定表 data/binding/ue_binding.json 负责把它解析成 /Game/Characters/Hero.Hero_C
    """

    kind: str = Field(description="character|scene|prop|animation|audio|material|vfx")
    name: str
    variant: str | None = None
    tags: list[str] = Field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.kind}/{self.name}" + (f":{self.variant}" if self.variant else "")


class IRBase(BaseModel):
    """所有 IR 节点的基类。"""

    id: str = Field(default_factory=lambda: new_id("node"))
    meta: Meta = Field(default_factory=Meta)

    model_config = {"extra": "forbid"}
