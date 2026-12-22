"""Mock 引擎：无 UE/Blender 环境也能跑通端到端，用于 CI 与结构自检。"""

from fiction2world.engines.blender.adapter import MockAdapter

__all__ = ["MockAdapter"]
