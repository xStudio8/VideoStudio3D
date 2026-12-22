"""Mock 适配器：把 WorldIR 原样 dump 成 JSON 场景清单。

用途：
  - CI 中无引擎依赖的端到端验证
  - 检查 WorldIR 是否被适配器完整消费（stats 里能看到各类对象数量）
  - 作为新引擎适配器实现的参考样板
"""

from __future__ import annotations

from typing import Any

from fiction2world.shared.ir.world.sequence import WorldIR
from fiction2world.shared.utils.jsonio import dump_json
from fiction2world.engines.base import BuildResult, EngineCapability
from fiction2world.engines.registry import register
@register("mock")
class MockAdapter:
    name = "mock"
    capability = EngineCapability(
        name="mock", length_unit="m", handedness="right", up_axis="Y",
        native_fps=24.0, sequencer=True, nla=True, path_tracing=True,
        realtime_gi=True, volumetric_fog=True, procedural_anim=True,
        lip_sync=True, native_temperature_light=True,
    )

    def __init__(self) -> None:
        self.ir: WorldIR | None = None
        self.handles: dict[str, str] = {}
        self.bindings: dict[str, Any] = {}
        self.config: dict[str, Any] = {}
        self.sequences: list[dict[str, Any]] = []

    # ---- 生命周期 ----
    def setup_project(self, config: dict) -> None:
        self.config = config

    def bind_assets(self, binding_path: str | None = None) -> None:
        if not binding_path:
            self.bindings = {}; return
        from fiction2world.shared.utils.yamlio import load_yaml
        from pathlib import Path
        p = Path(binding_path)
        if not p.exists():
            self.bindings = {}
            return
        data = load_yaml(p) if p.suffix in {".yaml", ".yml"} else __import__("json").loads(p.read_text())
        self.bindings = data or {}

    def spawn_actors(self, world_ir: WorldIR) -> dict[str, str]:
        self.ir = world_ir
        handles: dict[str, str] = {}
        for actor in world_ir.actors:
            handles[actor.id] = f"mock://actor/{actor.id}"
        for i, cam in enumerate(world_ir.cameras):
            handles[cam.id or f"cam_{i}"] = f"mock://camera/{cam.id}"
        for light in world_ir.lights:
            handles[light.id] = f"mock://light/{light.id}"
        self.handles = handles
        return dict(handles)

    def build_sequences(self, world_ir: WorldIR, handles: dict[str, str]) -> None:
        self.sequences = [s.model_dump() for s in world_ir.sequences]

    def apply_environment(self, world_ir: WorldIR) -> None:
        self.env = world_ir.environment.model_dump() if world_ir.environment else None

    def render(self, output_config: dict) -> str:
        return str(output_config.get("out", "out/mock/frame.png"))

    def save(self, path: str) -> None:
        from pathlib import Path as _P
        p = _P(path)
        if p.suffix != ".json":
            p.mkdir(parents=True, exist_ok=True); p = p / "scene.json"
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
        ir = self.ir
        payload = {
            "engine": "mock",
            "handles": self.handles,
            "environment": getattr(self, "env", None),
            "sequences": self.sequences,
            "stats": {
                "actors": len(ir.actors) if ir else 0,
                "cameras": len(ir.cameras) if ir else 0,
                "lights": len(ir.lights) if ir else 0,
                "sequences": len(ir.sequences) if ir else 0,
            },
        }
        dump_json(payload, str(p), stable=True)

    # 便于测试断言
    def build_result(self) -> BuildResult:
        return BuildResult(engine="mock", handles=dict(self.handles),
                           stats={"sequences": len(self.sequences)})
