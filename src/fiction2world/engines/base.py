"""引擎适配器抽象基类。

设计要点（回应 WorldIR 边界约定）：
1. 适配器的**唯一输入**是 WorldIR + 绑定表，禁止回头读 ScriptIR。
2. 适配器负责三件事：单位/坐标系换算、逻辑键→引擎路径解析、写出引擎工程。
3. 引擎专有概念（/Game 路径、bpy.data、Sequencer GUID）只允许出现在本层。
4. 能力差异用 capability 声明，而不是让上层 if engine == "ue" 分支。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Sequence

from fiction2world.shared.ir.world.sequence import WorldIR


@dataclass(frozen=True)
class EngineCapability:
    """引擎能力声明。ir2world 与 optimize 据此降级，避免上层写引擎名判断。"""

    name: str
    length_unit: str = "cm"          # 引擎原生长度单位
    handedness: str = "left"         # left | right
    up_axis: str = "Z"               # X | Y | Z
    native_fps: float = 24.0
    # 能力开关
    sequencer: bool = False          # 是否支持轨道化时间轴
    nla: bool = False                # 是否支持 NLA/动作堆叠
    path_tracing: bool = False       # 是否支持离线路径追踪
    realtime_gi: bool = False        # 是否支持实时 GI
    volumetric_fog: bool = False
    procedural_anim: bool = False   # 能否在引擎内跑程序化动画（否则需预烘焙）
    lip_sync: bool = False
    native_temperature_light: bool = False  # 灯光能否直接吃色温


@dataclass
class BuildResult:
    """一次 build 的产物清单。供 CLI 输出与测试断言。"""

    engine: str
    project_path: str | None = None
    handles: dict[str, str] = field(default_factory=dict)   # ir_id -> 引擎句柄
    unresolved_assets: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    renders: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    def ok(self) -> bool:
        return not self.unresolved_assets


class EngineAdapter(ABC):
    """所有引擎适配器的基类。生命周期：

        adapter = get("ue")
        adapter.setup_project(cfg)          # 建/开工程
        adapter.bind_assets(binding_path)   # 载入逻辑键映射
        handles = adapter.spawn_actors(ir)  # 建对象
        adapter.build_sequences(ir, handles)# 写轨道
        adapter.apply_environment(ir)       # 天空/雾/后处理
        adapter.save(path)
        adapter.render(cfg)                 # 可选
    """

    name: str = ""
    capability: EngineCapability = EngineCapability(name="base")

    # ---------------- 生命周期 ----------------

    @abstractmethod
    def setup_project(self, config: dict) -> None:
        """初始化工程/场景。config 来自 configs/{engine}.yaml。"""

    @abstractmethod
    def bind_assets(self, binding_path: str) -> None:
        """加载资产绑定表（逻辑 key → 引擎路径）。"""

    @abstractmethod
    def spawn_actors(self, world_ir: WorldIR) -> dict[str, str]:
        """生成 Actor/对象，返回 {ir_id: engine_handle}。"""

    @abstractmethod
    def build_sequences(self, world_ir: WorldIR, handles: dict[str, str]) -> None:
        """写入动画/相机/灯光轨道。"""

    @abstractmethod
    def apply_environment(self, world_ir: WorldIR) -> None:
        """应用天空/雾/天气/后处理。"""

    @abstractmethod
    def render(self, output_config: dict) -> str:
        """提交渲染，返回输出路径。"""

    @abstractmethod
    def save(self, path: str) -> None:
        """保存工程/场景。"""

    # ---------------- 可选钩子 ----------------

    def pre_build(self, world_ir: WorldIR) -> WorldIR:
        """构建前最后一次调整 IR（如按能力降级）。默认原样返回。"""
        return world_ir

    def post_build(self, result: BuildResult) -> BuildResult:
        return result

    def teardown(self) -> None:
        """释放引擎资源。无状态适配器可空实现。"""

    # ---------------- 便利能力判断 ----------------

    def supports(self, feature: str) -> bool:
        return bool(getattr(self.capability, feature, False))

    def ensure_ready(self) -> None:
        """检查引擎环境是否可用。不可用应抛 RuntimeError，附安装提示。"""

    # ---------------- 上下文管理 ----------------

    def __enter__(self) -> "EngineAdapter":
        self.ensure_ready()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.teardown()

    # ---------------- 共享换算helper（子类必须用，禁止各自实现）----------------

    def to_engine_length(self, meters: float) -> float:
        """米 → 引擎原生长度单位。"""
        from fiction2world.engines.shared.units.length import m_to_cm
        if self.capability.length_unit == "cm":
            return m_to_cm(meters)
        return meters

    def to_engine_point(self, xyz: Sequence[float]) -> tuple[float, float, float]:
        """IR 坐标 → 引擎坐标（轴交换 + 长度缩放）。"""
        from fiction2world.engines.shared.units.coords import convert_point
        v = convert_point(tuple(xyz), "IR", self.name)  # type: ignore[arg-type]
        return (v.x, v.y, v.z)

    def seconds_to_frames(self, seconds: float) -> int:
        from fiction2world.engines.shared.units.timebase import seconds_to_frames
        return seconds_to_frames(seconds, self.capability.native_fps)
