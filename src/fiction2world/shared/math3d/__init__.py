"""纯 Python 3D 数学。不引入引擎数学库，保证 shared 可脱离引擎单测。"""

from fiction2world.shared.math3d.curve import CubicKey, sample_hermite, sample_bezier, catmull_rom, ease_in_out
from fiction2world.shared.math3d.matrix import Mat4, look_at, perspective, orthographic
from fiction2world.shared.math3d.quat import slerp
from fiction2world.shared.math3d.solver import solve_ik_2bone, solve_look_at
from fiction2world.shared.math3d.vector import (clamp, cross, distance, dot, lerp, normalize, reflect,
                     smoothstep, transform_point)

__all__ = [
    "CubicKey", "sample_hermite", "sample_bezier", "catmull_rom", "ease_in_out",
    "Mat4", "look_at", "perspective", "orthographic",
    "slerp",
    "solve_ik_2bone", "solve_look_at",
    "clamp", "cross", "distance", "dot", "lerp", "normalize", "reflect",
    "smoothstep", "transform_point",
]
