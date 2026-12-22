"""后处理：color_grade / exposure_bias → EnvironmentIR（引擎无关）。"""
from __future__ import annotations
from fiction2world.shared.ir.world.environment import EnvironmentIR

_GRADES = {
    "cool_blue": {"white_balance_k": 7500, "saturation": 1.10, "vignette": 0.30, "exposure_bias": -0.5},
    "warm": {"white_balance_k": 4800, "saturation": 1.05, "vignette": 0.15},
    "neutral": {},
    "noir": {"saturation": 0.35, "vignette": 0.45, "contrast": 1.25},
    "desaturated": {"saturation": 0.7},
}


def apply_color_grade(env: EnvironmentIR, grade: str | None = None,
                      exposure_bias: float | None = None) -> EnvironmentIR:
    g = dict((_GRADES.get(grade or "neutral") or {}))
    eb = g.pop("exposure_bias", 0.0) + (exposure_bias or 0.0)
    for k, v in g.items():
        if hasattr(env, k):
            setattr(env, k, v)
    if eb and hasattr(env, "exposure_ev"):
        try:
            env.exposure_ev = float(env.exposure_ev) + float(exposure_bias)
        except (TypeError, ValueError):
            env.exposure_ev = eb
    return env
