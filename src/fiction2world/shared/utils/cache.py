"""极简缓存：内容哈希 + 磁盘缓存。用于避免重复转译同一份 ScriptIR。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from fiction2world.shared.utils.jsonio import stable_dumps


def hash_json(obj: Any) -> str:
    raw = stable_dumps(obj).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def disk_cache(cache_dir: str | Path, key: str, producer: Callable[[], Any],
               enabled: bool = True) -> Any:
    """命中则直接返回缓存内容，未命中则调用 producer 并落盘。"""
    if not enabled:
        return producer()
    d = Path(cache_dir)
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    value = producer()
    f.write_text(stable_dumps(value), encoding="utf-8")
    return value
