"""逻辑键 → /Game 路径解析。WorldIR 中只允许 AssetKey，路径只活在绑定表里。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fiction2world.shared.ir.common import AssetKey


@dataclass
class ResolveReport:
    resolved: dict[str, str] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)

    def key(self, k: AssetKey) -> str:
        return f"{k.kind}/{k.name}" + (f":{k.variant}" if k.variant else "")


class BindingResolver:
    def __init__(self, bindings: dict[str, Any] | None = None,
                 fallback_prefix: str = "/Game/_F2W_Missing") -> None:
        self.bindings = bindings or {}
        self.fallback_prefix = fallback_prefix
        self.report = ResolveReport()

    @classmethod
    def from_file(cls, path: str, **kw: Any) -> "BindingResolver":
        from pathlib import Path
        p = Path(path)
        if not p.exists():
            return cls(**kw)
        if p.suffix in {".yaml", ".yml"}:
            from fiction2world.shared.utils.yamlio import load_yaml
            return cls(load_yaml(p) or {}, **kw)
        from fiction2world.shared.utils.jsonio import load_json
        return cls(load_json(p) or {}, **kw)

    def resolve(self, key: AssetKey) -> str:
        """返回 /Game 路径。缺失时返回占位路径并记入 missing（由上层汇总告警）。"""
        ident = self.report.key(key)
        table = self.bindings.get(key.kind, {})
        path = table.get(key.name)
        if isinstance(path, dict) :
            path = path.get(key.variant or "default")
        if not path:
            self.report.missing.append(ident)
            return f"{self.fallback_prefix}/{key.kind}/{key.name}"
        self.report.resolved[ident] = path
        return str(path)
