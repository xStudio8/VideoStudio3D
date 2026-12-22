"""unreal 模块隔离层。

整个 UE 适配器里**只有本文件**允许 `import unreal`。
非 UE 环境（编辑器外 / CI）下 unreal 不可用，适配器退化为"离线下发"模式：
把要执行的操作写成 JSON 指令，由 UE 内的脚本消费。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class UEBridge:
    def __init__(self) -> None:
        self._unreal = None
        self.offline_log: list[dict[str, Any]] = []

    @property
    def available(self) -> bool:
        if self._unreal is not None:
            return True
        try:
            import unreal  # type: ignore
            self._unreal = unreal
            return True
        except Exception:
            return False

    def call(self, op: str, **kwargs: Any) -> Any:
        """在线时调用 UE API；离线时记录指令。"""
        if self.available:
            fn = getattr(self._unreal, op, None)
            if fn is not None:
                return fn(**kwargs)
        self.offline_log.append({"op": op, "args": kwargs})
        return None

    def dump_offline(self, path: str) -> str:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.offline_log, ensure_ascii=False, indent=2,
                                default=str), encoding="utf-8")
        return str(p)
