"""天气/时间 → 环境（引擎无关）。数值来自 presets/weather.json。"""
from __future__ import annotations

import json
from pathlib import Path

from fiction2world.shared.ir.world.environment import EnvironmentIR
from fiction2world.script2ir.enums import norm_enum

_PRESETS = Path(__file__).resolve().parents[4] / "presets"
_cache: dict | None = None

_TIME_MAP = {
    "dawn": 5.5, "morning": 8.5, "noon": 12.5, "afternoon": 15.5,
    "dusk": 18.5, "evening": 20.5, "night": 23.0, "midnight": 0.5,
}


def _load(name: str) -> dict:
    global _cache
    if _cache is None:
        p = _PRESETS / "weather.json"
        _cache = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _cache.get(name, {})


def time_of_day_to_hour(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower()
    if s in _TIME_MAP:
        return _TIME_MAP[s]
    try:
        return float(s)
    except ValueError:
        return None


def weather_preset(weather: str | None) -> dict:
    w = (norm_enum("weather", weather, default=None) or "").lower()
    p = _load(w) if w else {}
    if w and not p:
        import logging
        logging.getLogger(__name__).warning("天气预设缺失: %s（presets/weather.json）", w)
    return dict(p)


def apply_weather(env: EnvironmentIR, weather: str | None,
                  override: dict | None = None) -> EnvironmentIR:
    """按预设把天气写到 env 上。override 形如 {"fog_density_override":..,"exposure_bias":..}。"""
    p = weather_preset(weather)
    if not p:
        return env
    from fiction2world.shared.ir.common import AssetKey
    from fiction2world.shared.units.color import hex_to_color
    env.weather = (norm_enum("weather", weather, default=None) or env.weather)
    env.fog_enabled = p.get("fog_density", 0) > 0
    env.fog_density = p.get("fog_density", env.fog_density)
    hx = p.get("fog_color_hex")
    if hx:
        env.fog_color = hex_to_color(hx)
    env.exposure_ev = p.get("exposure_ev", env.exposure_ev)
    env.white_balance_k = p.get("white_balance_k", env.white_balance_k)
    env.saturation = p.get("saturation", env.saturation)
    env.vignette = p.get("vignette", env.vignette)
    for v in p.get("vfx") or []:
        if isinstance(v, dict) and v.get("asset"):
            env.vfx_assets.append(AssetKey(kind="vfx", name=v["asset"], tags=[v.get("effect", "")]))
    if override:
        od = override.get("fog_density_override")
        if od is not None:
            env.fog_density = float(od)
            env.fog_enabled = float(od) > 0
        eb = override.get("exposure_bias")
        if eb is not None:
            try:
                env.exposure_ev = float(env.exposure_ev) + float(eb)
            except (TypeError, ValueError):
                env.exposure_ev = eb
    return env
