"""IR 数据模型。script 目录是 AI 解析层产物，world 目录是引擎无关的通用 3D 描述。"""

from fiction2world.shared.ir.common import (AssetKey, Color, Curve, IRBase, Interpolation, Keyframe,
                     Meta, Ref, Rot3, Tag, TimeRange, Track, Transform, Vec2,
                     Vec3, Vec4, new_id)
from fiction2world.shared.ir.script import (ActionIR, DialogueIR, EpisodeIR, ScriptIR, ShotIR)
from fiction2world.shared.ir.world import (ActorIR, AudioIR, CameraIR, ClipRef, EnvironmentIR,
                    LightIR, PropIR, SequenceIR, WorldIR)
from fiction2world.shared.ir.serializer import dump_ir, load_ir, validate_ir

__all__ = [
    "new_id", "AssetKey", "Color", "Curve", "IRBase", "Interpolation",
    "Keyframe", "Meta", "Ref", "Rot3", "Tag", "TimeRange", "Track",
    "Transform", "Vec2", "Vec3", "Vec4",
    "ScriptIR", "EpisodeIR", "ShotIR", "ActionIR", "DialogueIR",
    "WorldIR", "SequenceIR", "ActorIR", "PropIR", "CameraIR", "LightIR",
    "EnvironmentIR", "ClipRef", "AudioIR",
    "load_ir", "dump_ir", "validate_ir",
]
