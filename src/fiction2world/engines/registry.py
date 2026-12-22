"""引擎注册表。延迟导入：没装 UE/Blender 环境也能 import 本包、跑纯 IR 测试。

加载顺序约定：
    mock 永远先加载。它是零依赖的参考实现，也是 CI 与单测的兜底，
    即使 UE/Blender 适配器导入失败，mock 也必须可用。

环境变量：
    F2W_SKIP_ENGINES  逗号分隔的引擎名，跳过这些内置适配器的导入
                      （mock 不可跳过，会被强制忽略）
"""

from __future__ import annotations

import importlib
import os

from fiction2world.engines.base import EngineAdapter

_REGISTRY: dict[str, type[EngineAdapter]] = {}
_MISSING: dict[str, str] = {}
_SKIP: set[str] = set()
_LOADED = False

# mock 放第一个：零依赖，必须先于可能失败的 ue/blender 完成注册
_BUILTINS: dict[str, str] = {
    "mock": ".mock",
    "ue": ".ue",
    "blender": ".blender",
}

# 无论 F2W_SKIP_ENGINES 怎么设，这些都不允许被跳过
_UNSKIPPABLE = {"mock"}


def register(name: str):
    """类装饰器：登记适配器。name 需与 coords 约定中的引擎名一致。"""

    def deco(cls: type[EngineAdapter]):
        cls.name = name
        _REGISTRY[name] = cls
        _MISSING.pop(name, None)
        return cls

    return deco


def _skip_set() -> set[str]:
    raw = os.environ.get("F2W_SKIP_ENGINES", "")
    return {x.strip() for x in raw.split(",") if x.strip()} - _UNSKIPPABLE


def load_builtin(force: bool = False) -> None:
    """按需导入内置适配器。缺依赖的引擎只记录原因，不影响其他引擎可用。"""
    global _LOADED
    if _LOADED and not force:
        return
    if force:
        _LOADED = False
        _REGISTRY.clear()
        _MISSING.clear()

    _SKIP.clear()
    _SKIP.update(_skip_set())

    for name, mod in _BUILTINS.items():
        if name in _REGISTRY or name in _SKIP:
            continue
        try:
            importlib.import_module(mod, __package__)
        except Exception as exc:  # noqa: BLE001 - 引擎缺失属预期，只记录
            _MISSING[name] = f"{type(exc).__name__}: {exc}"
    _LOADED = True


def missing_engines() -> dict[str, str]:
    """返回因依赖缺失不可用的引擎及原因。"""
    load_builtin()
    return dict(_MISSING)


def list_engines() -> list[str]:
    load_builtin()
    return sorted(_REGISTRY)


def get(name: str, **kwargs) -> EngineAdapter:
    load_builtin()
    if name not in _REGISTRY:
        hint = f"，可选: {list_engines()}"
        if name in _MISSING:
            hint += f"（{name} 依赖缺失: {_MISSING[name]}）"
        raise KeyError(f"未知引擎: {name}{hint}")
    return _REGISTRY[name](**kwargs)
