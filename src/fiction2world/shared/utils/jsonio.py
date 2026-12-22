"""JSON 读写。稳定的键排序，保证同一 IR 产出逐字节可复现（便于 diff 与缓存）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def stable_dumps(obj: Any, indent: int = 2) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=indent, sort_keys=True,
                      separators=(",", ": "), default=_default)


def _default(o: Any) -> Any:
    if isinstance(o, BaseModel):
        return o.model_dump(exclude_none=True)
    if hasattr(o, "__iter__") and not isinstance(o, (str, bytes)):
        return list(o)
    raise TypeError(f"不可序列化: {type(o).__name__}")


def load_json(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"JSON 不存在: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def dump_json(obj: Any, path: str | Path, stable: bool = True) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = stable_dumps(obj) if stable else json.dumps(obj, ensure_ascii=False, indent=2)
    p.write_text(text, encoding="utf-8")
    return p
