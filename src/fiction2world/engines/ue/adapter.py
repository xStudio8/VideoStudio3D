"""UE 适配器：WorldIR → UE 场景 / Sequencer / MRQ 渲染。"""
from __future__ import annotations
from pathlib import Path
from typing import Any
from fiction2world.engines.base import BuildResult, EngineCapability, EngineAdapter
from fiction2world.engines.registry import register
from fiction2world.engines.ue.bridge import UEBridge
from fiction2world.engines.ue.bind.resolver import BindingResolver
from fiction2world.shared.ir.world.sequence import WorldIR


@register("ue")
class UEAdapterImpl(EngineAdapter):
    capability = EngineCapability(name="ue", length_unit="cm", handedness="left",
        up_axis="Z", native_fps=24.0, sequencer=True, realtime_gi=True,
        volumetric_fog=True, procedural_anim=True, lip_sync=True)

    def __init__(self) -> None:
        self.bridge = UEBridge()
        self.resolver: BindingResolver | None = None
        self.handles: dict[str, str] = {}
        self.config: dict[str, Any] = {}

    def ensure_ready(self) -> None:
        if not self.bridge.available:
            raise RuntimeError("未检测到 unreal 模块：请在 UE 编辑器 Python 环境运行，"
                               "或使用 --offline 写指令清单")

    def setup_project(self, config: dict) -> None:
        self.config = config
        self.bridge.call("new_level" if config.get("new_level") else "open_level",
                         path=config.get("level"))

    def bind_assets(self, binding_path: str) -> None:
        self.resolver = BindingResolver.from_file(binding_path)

    def spawn_actors(self, world_ir: WorldIR) -> dict[str, str]:
        from fiction2world.engines.ue.spawn.character import spawn_character
        from fiction2world.engines.ue.spawn.camera import spawn_camera
        from fiction2world.engines.ue.spawn.light import spawn_light
        from fiction2world.engines.ue.spawn.prop import spawn_prop
        self.handles = {}
        for a in world_ir.actors:
            self.handles[a.id] = spawn_character(self, a)
        for p in world_ir.props:
            self.handles[p.id] = spawn_prop(self, p)
        for c in world_ir.cameras:
            self.handles[c.id] = spawn_camera(self, c)
        for l in world_ir.lights:
            self.handles[l.id] = spawn_light(self, l)
        return dict(self.handles)

    def build_sequences(self, world_ir: WorldIR, handles: dict[str, str]) -> None:
        from fiction2world.engines.ue.sequencer.factory import build_all
        build_all(self, world_ir, handles)

    def apply_environment(self, world_ir: WorldIR) -> None:
        from fiction2world.engines.ue.material.post_process import apply_environment
        apply_environment(self, world_ir.environment)

    def render(self, output_config: dict) -> str:
        from fiction2world.engines.ue.render.mrq_job import submit
        return submit(self, output_config)

    def save(self, path: str) -> None:
        p = Path(path)
        if p.suffix:
            p.parent.mkdir(parents=True, exist_ok=True)
        else:
            p.mkdir(parents=True, exist_ok=True)
            p = p / "scene"
        self.bridge.call("save_current_level", path=str(p))
        if self.bridge.offline_log:
            out = Path(path).with_suffix(".ue_commands.json")
            self.bridge.dump_offline(str(out))

    def teardown(self) -> None:
        self.bridge.offline_log.clear()

UEAdapter = UEAdapterImpl
