"""情绪/时间 → 灯光模板（引擎无关）。"""
from __future__ import annotations
from fiction2world.shared.ir.common import AssetKey, Rot3, Transform, Vec3, new_id
from fiction2world.shared.ir.world.light import LightIR

_PRESETS = {
    "温暖": [("key", 3.2, 3200, 5400), ("fill", 1.0, 5000, 6500)],
    "冷峻": [("key", 3.0, 7000, 5600), ("fill", 0.6, 8000, 7000)],
    "紧张": [("key", 4.0, 6000, 5200)],
    "日常": [("key", 3.0, 5000, 5600), ("fill", 1.2, 6500, 6500)],
}


def mood_to_lights(mood: str | None) -> list[LightIR]:
    out = []
    preset = _PRESETS.get(mood or "日常", _PRESETS["日常"])
    for role, intensity, temp, rot in preset:
        out.append(LightIR(id=new_id("light"),
                           light_type="point" if role == "fill" else "spot",
                           transform=Transform(rotation=Rot3(0, rot, 0)),
                           intensity_lux=intensity * 1000.0, color_temp_k=float(temp)))
    return out
