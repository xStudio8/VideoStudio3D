"""端到端编排：md/JSON → ScriptIR → WorldIR → 引擎。"""
from __future__ import annotations
from pathlib import Path
from typing import Any
from fiction2world.config import load_config
from fiction2world.ir2world import translate
from fiction2world.shared.ir import ScriptIR, WorldIR, dump_ir, load_ir
from fiction2world.shared.utils.logging_conf import get_logger

log = get_logger("pipeline")


def _dump_log(problems: list[str], path: Path) -> Path:
    from fiction2world.shared.utils.jsonio import dump_json
    path.parent.mkdir(parents=True, exist_ok=True)
    dump_json({"problems": problems}, path, stable=True)
    return path


class Pipeline:
    def parse(self, input_path: str, out: str = "data/parsed") -> ScriptIR:
        from fiction2world.script2ir.loader import load_source
        from fiction2world.script2ir.parser import parse
        from fiction2world.script2ir.normalizer import normalize
        from fiction2world.script2ir.validator import validate
        src = load_source(input_path)
        ir = normalize(parse(src))
        problems = validate(ir)
        p = Path(out) / "script.json"
        dump_ir(ir, p)
        if problems:
            log.warning("ScriptIR 校验发现 %d 个问题，详见 %s", len(problems),
                        _dump_log(problems, Path(out) / "_parse_log.json"))
        log.info("ScriptIR → %s", p)
        return ir

    def world(self, input_path: str, out: str = "out/world_ir.json") -> WorldIR:
        data = load_ir(input_path, ScriptIR)
        w = translate(data)
        dump_ir(w, out)
        log.info("WorldIR → %s（actors=%d cameras=%d sequences=%d）",
                 out, len(w.actors), len(w.cameras), len(w.sequences))
        return w

    def build(self, world_ir_path: str, engine: str, binding: str | None = None,
              render: bool = False, out: str = "out", config_name: str = "default") -> Any:
        from fiction2world.engines import get
        cfg = load_config(engine, config_name)
        w = load_ir(world_ir_path, WorldIR)
        adapter = get(engine)
        adapter.setup_project(cfg)
        adapter.bind_assets(binding or cfg.get("binding", {}).get(engine, ""))
        handles = adapter.spawn_actors(w)
        adapter.build_sequences(w, handles)
        adapter.apply_environment(w)
        out_root = Path(out)
        out_root.mkdir(parents=True, exist_ok=True)
        path = str(out_root / engine / "scene")
        if binding is None:
            cand = Path("data/binding") / f"{engine}_binding.json"
            if cand.exists():
                binding = str(cand)
            elif engine != "mock":
                pass
        adapter.save(path)
        try:
            adapter.export_scripts(out_root / engine)  # type: ignore[attr-defined]
        except AttributeError:
            pass
        if render:
            adapter.render({"out": str(Path(out) / engine / "render")})
        log.info("[%s] build 完成，对象 %d 个 → %s", engine, len(handles), path)
        return adapter

    def run(self, args: Any) -> Any:
        cmd = args.cmd
        if cmd == "parse":
            return self.parse(args.input, args.out)
        if cmd == "world":
            return self.world(args.input, args.out)
        if cmd == "build":
            return self.build(args.input, args.engine, args.binding, args.render, args.out)
        raise ValueError(cmd)
