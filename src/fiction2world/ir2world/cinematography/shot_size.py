"""景别语义 → 焦段/拍摄距离（引擎无关）。数值来自 presets/shot_size.json。"""
from __future__ import annotations
from pathlib import Path
import json

_DEFAULT = {"特写": {"lens_mm": 85, "distance_m": 1.2}, "近景": {"lens_mm": 50, "distance_m": 2.0},
            "中景": {"lens_mm": 35, "distance_m": 3.5}, "全景": {"lens_mm": 24, "distance_m": 6.0},
            "远景": {"lens_mm": 16, "distance_m": 12.0}}
_cache: dict | None = None


def _presets() -> dict:
    global _cache
    if _cache is None:
        p = Path(__file__).resolve().parents[4] / "presets" / "shot_size.json"
        _cache = json.loads(p.read_text()) if p.exists() else _DEFAULT
    return _cache


def shot_size_to_camera(size: str | None) -> dict:
    if not size:
        return {"lens_mm": 35}
    p = _presets().get(size, _DEFAULT.get(size, {}))
    return {"lens_mm": p.get("lens_mm", 35), "distance_m": p.get("distance_m", 3.5)}
