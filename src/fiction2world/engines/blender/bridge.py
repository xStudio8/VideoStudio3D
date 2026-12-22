"""bpy 模块隔离层。只有本文件允许 import bpy；脚本在 Blender 内运行时可用。"""
from __future__ import annotations
from typing import Any


class BPyBridge:
    def __init__(self) -> None:
        self._bpy = None
        self.offline_log: list[dict[str, Any]] = []

    @property
    def available(self) -> bool:
        if self._bpy is not None:
            return True
        try:
            import bpy  # type: ignore
            self._bpy = bpy
            return True
        except Exception:
            return False

    def call(self, op: str, **kwargs: Any) -> Any:
        fn = getattr(self._bpy.ops, op, None) if self.available else None
        if fn is not None:
            try:
                return fn(**kwargs)
            except Exception:
                pass
        self.offline_log.append({"op": op, "args": kwargs})
        return None
