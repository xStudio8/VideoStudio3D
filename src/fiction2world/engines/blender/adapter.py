"""Blender 适配器：WorldIR → .blend 场景 / F-Curve / 渲染。"""
from __future__ import annotations
from pathlib import Path
from typing import Any
from fiction2world.engines.base import BuildResult, EngineCapability, EngineAdapter
from fiction2world.engines.registry import register
from fiction2world.engines.blender.bridge import BPyBridge


@register("blender")
class BlenderAdapter(EngineAdapter):
    capability = EngineCapability(name="blender", length_unit="m", handedness="right",
        up_axis="Z", native_fps=24.0, nla=True, path_tracing=True,
        volumetric_fog=True, procedural_anim=True)

    def __init__(self) -> None:
        self.bridge = BPyBridge()
        self.bindings: dict[str, Any] = {}
        self.handles: dict[str, str] = {}
        self.config: dict[str, Any] = {}

    def ensure_ready(self) -> None:
        if not self.bridge.available:
            raise RuntimeError("未检测到 bpy：请用 blender -b --python 运行，或使用 mock 引擎")

    def setup_project(self, config: dict) -> None:
        self.config = config
        if config.get("clean"):
            self.bridge.call("wm.read_homefile")

    def bind_assets(self, binding_path: str) -> None:
        p = Path(binding_path)
        if not p.exists():
            self.bindings = {}
            return
        from fiction2world.shared.utils.yamlio import load_yaml
        from fiction2world.shared.utils.jsonio import load_json
        self.bindings = (load_yaml(p) if p.suffix in {".yaml", ".yml"} else load_json(p)) or {}

    def spawn_actors(self, world_ir):
        from fiction2world.engines.blender.spawn.character import spawn_character
        from fiction2world.engines.blender.spawn.camera import spawn_camera
        from fiction2world.engines.blender.spawn.light import spawn_light
        from fiction2world.engines.blender.spawn.prop import spawn_prop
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

    def build_sequences(self, world_ir, handles):
        from fiction2world.engines.blender.animation.fcurve import build_tracks
        build_tracks(self, world_ir, handles)

    def apply_environment(self, world_ir):
        from fiction2world.engines.blender.world.sky import apply_sky
        from fiction2world.engines.blender.world.volume import apply_fog
        env = world_ir.environment
        if env is None:
            return
        apply_sky(self, getattr(env, "sky", None))
        apply_fog(self, getattr(env, "fog", None))

    def render(self, output_config: dict) -> str:
        from fiction2world.engines.blender.render.cycles_config import render
        return render(self, output_config)

    def save(self, path: str) -> None:
        p = Path(path)
        if p.suffix != ".blend":
            p.mkdir(parents=True, exist_ok=True)
            p = p / "scene.blend"
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
        self.bridge.call("wm.save_mainfile", filepath=str(p))
        if self.bridge.offline_log:
            (p.parent / "blender_commands.json").write_text(
                __import__("json").dumps(self.bridge.offline_log, ensure_ascii=False, indent=2, default=str))
        if self.bridge.offline_log:
            Path(path).with_suffix(".blender_commands.json").write_text(
                __import__("json").dumps(self.bridge.offline_log, ensure_ascii=False, indent=2, default=str))
