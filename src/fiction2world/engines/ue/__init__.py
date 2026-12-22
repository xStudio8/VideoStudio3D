"""UE 适配器。unreal 模块只在 bridge 内延迟导入，无 UE 环境也可 import 本模块。"""
from fiction2world.engines.blender.adapter import UEAdapter

__all__ = ["UEAdapter"]
