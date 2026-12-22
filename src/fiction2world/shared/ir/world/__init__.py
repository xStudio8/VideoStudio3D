"""WorldIR —— 引擎无关的通用 3D 描述。"""

from fiction2world.shared.ir.world.actor import ActorIR, LightRef, PropIR
from fiction2world.shared.ir.world.animation import ClipRef
from fiction2world.shared.ir.world.audio import AudioIR
from fiction2world.shared.ir.world.camera import CameraIR
from fiction2world.shared.ir.world.environment import EnvironmentIR
from fiction2world.shared.ir.world.light import LightIR
from fiction2world.shared.ir.world.sequence import SequenceIR, WorldIR

__all__ = ["ActorIR", "PropIR", "LightRef", "ClipRef", "AudioIR", "CameraIR",
           "LightIR", "EnvironmentIR", "SequenceIR", "WorldIR"]
