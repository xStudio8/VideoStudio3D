"""场景陈设：scene dressing → PropIR 列表（引擎无关）。"""
from __future__ import annotations
from fiction2world.shared.ir.common import AssetKey, Transform, Vec3
from fiction2world.shared.ir.world.actor import PropIR


def dressing_to_props(dressing: list | None) -> list[PropIR]:
    out: list[PropIR] = []
    for i, d in enumerate(dressing or []):
        if not isinstance(d, dict):
            continue
        pid = d.get("prop_id") or d.get("id") or f"prop_{i:03d}"
        pos = d.get("position_m") or [0.0, 0.0, 0.0]
        sc = d.get("scale", 1.0)
        scale = (sc, sc, sc) if isinstance(sc, (int, float)) else tuple(sc)
        out.append(PropIR(id=d.get("id", f"prop_{i:03d}"), asset=AssetKey(kind="props", name=pid),
                          transform=Transform(location=Vec3(*pos), scale=Vec3(*scale))))
    return out
