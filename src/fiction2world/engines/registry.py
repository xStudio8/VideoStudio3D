"""引擎注册表。延迟导入：没装 UE/Blender 环境也能 import 本包、跑纯 IR 测试。"""

from __future__ import annotations

import importlib
from typing import Iterable

from fiction2world.engines.base import EngineAdapter

_REGISTRY: dict[str, type[EngineAdapter]] = {}
_BUILTINS = {
    "ue": ".ue",
    "blender": ".blender",
    "mock": ".mock",
}
_LOADED = False
import os
if os.environ.get('F2W_SKIP_ENGINES'):
    _BUILTINS = {'mock': '.mock'}


def register(name: str):
    """类装饰器：登记适配器。name 需与 coords 约定中的引擎名一致。"""
    def deco(cls: type[EngineAdapter]):
        cls.name = name
        _REGISTRY[name] = cls
        return cls
    return deco


def load_builtin(force: bool = False) -> None:
    """按需导入内置适配器。缺依赖的引擎只告警，不影响其他引擎可用。"""
    global _LOADED
    if force:
        _LOADED = False
    names = dict(_BUILTINS)
    _skip.clear()
    if os.environ.get("F2W_SKIP_ENGINES"):
        _skip.update(x.strip() for x in os.environ["F2W_SKIP_ENGINES"].split(",") if x.strip())
        skip = {x.strip() for x in os.environ["F2W_SKIP_ENGINES"].split(",") if x.strip()}
        names = {k: v for k, v in _BUILTINS.items() if k not in skip or k == "mock"}
        names.setdefault("mock", ".mock")
    if _LOADED and not force:
        return
    for name, mod in names.items():
        if name in _REGISTRY or name in _missing or name in _skip or (_LOADED and name=='ue' and 'blender' in _REGISTRY):
            continue
        try:
            importlib.import_module(mod, __package__)
        except Exception as exc:  # noqa: BLE001 - 引擎缺失属预期
            _missing[name] = str(exc)
    _LOADED = True
    for _n in list(_REGISTRY):
        _missing.pop(_n, None)
    if skip_env := os.environ.get("F2W_SKIP_ENGINES"):
        for _n in {x.strip() for x in skip_env.split(",")}:
            _missing.pop(_n, None)


_missing: dict[str, str] = {}
_skip: set[str] = set()


def missing_engines() -> dict[str, str]:
    """返回因依赖缺失不可用的引擎及原因。"""
    load_builtin()
    return dict(_missing)


def list_engines() -> list[str]:
    load_builtin()
    return sorted(_REGISTRY)


def get(name: str, **kwargs) -> EngineAdapter:
    load_builtin()
    if name not in _REGISTRY:
        hint = f"，可选: {list_engines()}"
        if name in _missing:
            hint += f"（{name} 依赖缺失: {_missing[name]}）"
        raise KeyError(f"未知引擎: {name}{hint}")
    return _REGISTRY[name](**kwargs)
