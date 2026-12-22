"""逻辑键 → .blend / 集合路径。与 UE 的 BindingResolver 同构，但路径语义不同。"""
from __future__ import annotations
from typing import Any


class BlenderBindingResolver:
    def __init__(self, bindings: dict[str, Any] | None = None) -> None:
        self.bindings = bindings or {}
        self.missing: list[str] = []

    def resolve(self, key) -> str:
        ident = f"{key.kind}/{key.name}"
        table = self.bindings.get(key.kind, {})
        v = table.get(key.name)
        if isinstance(v, dict):
            v = v.get(key.variant or "default")
        if not v:
            self.missing.append(ident)
            return f"{ident}"  # 占位：同名空对象
        return str(v)
