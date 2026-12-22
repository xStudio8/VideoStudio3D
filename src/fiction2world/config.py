"""配置加载：configs/default.yaml + configs/{engine}.yaml 合并。"""
from __future__ import annotations
from pathlib import Path
from typing import Any
from fiction2world.shared.utils.yamlio import load_yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(engine: str | None = None, name: str = "default") -> dict[str, Any]:
    cfg = load_yaml(ROOT / "configs" / f"{name}.yaml") or {}
    if engine:
        ec = ROOT / "configs" / f"{engine}.yaml"
        if ec.exists():
            cfg.update(load_yaml(ec) or {})
    cfg.setdefault("binding", {}).setdefault("ue", str(ROOT / "data/binding/ue_binding.json"))
    cfg.setdefault("binding", {}).setdefault("blender", str(ROOT / "data/binding/blender_binding.json"))
    return cfg
