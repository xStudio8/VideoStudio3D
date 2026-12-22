"""引擎适配层。新增引擎 = 新建一个子包 + @register，无需改动上层。"""

from fiction2world.engines.base import BuildResult, EngineAdapter, EngineCapability
from fiction2world.engines.registry import get, missing_engines, list_engines, load_builtin, register

__all__ = ["EngineAdapter", "EngineCapability", "BuildResult",
           "register", "get", "list_engines", "load_builtin"]

from .registry import get, list_engines, register, load_builtin  # noqa: F401,E402
