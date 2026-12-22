import argparse
import sys
from fiction2world.pipeline import Pipeline


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="f2w", description="小说 → ScriptIR → WorldIR → UE/Blender")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("parse", help="小说 md → ScriptIR")
    sp.add_argument("input")
    sp.add_argument("-o", "--out", default="data/parsed")
    wp = sub.add_parser("world", help="ScriptIR → WorldIR")
    wp.add_argument("input")
    wp.add_argument("-o", "--out", default="out/world_ir.json")
    bp = sub.add_parser("build", help="WorldIR → 引擎工程")
    bp.add_argument("input")
    bp.add_argument("--engine", choices=["ue", "blender", "mock"], required=True)
    bp.add_argument("--binding")
    bp.add_argument("--out", default="out")
    bp.add_argument("--render", action="store_true")
    vp = sub.add_parser("validate", help="IR 自检")
    vp.add_argument("input")
    vp.add_argument("--json", action="store_true", help="机器可读报告")
    dp = sub.add_parser("demo", help="内置端到端演示")
    p.add_argument("--out", default="out", help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.cmd == "validate":
        return _validate(args.input, args.json)
    if args.cmd == "demo":
        return _demo()
    Pipeline().run(args)
    return 0


def _validate(path, as_json):
    import json as _j
    from fiction2world.script2ir.validator import validate as v_script
    from fiction2world.shared.ir.script.episode import ScriptIR
    from fiction2world.shared.ir.world.sequence import WorldIR
    from fiction2world.shared.utils.yamlio import load_yaml
    import importlib
    problems = []
    try:
        mod = importlib.import_module('fiction2world.shared.utils.jsonio')
        data = mod.load_json(path) if hasattr(mod, 'load_json') else None
    except Exception:
        data = None
    if data is None:
        print(f"无法读取: {path}")
        return 2
    ver = data.get('ir_version') or data.get('script_version')
    if ver:
        w = _load_model(path, WorldIR)
        problems = w.validate_refs()
    else:
        s = _load_model(path, ScriptIR)
        problems = v_script(s)
    if as_json:
        print(_j.dumps({"problems": problems}, ensure_ascii=False, indent=2))
    else:
        print(f"检查完成：{len(problems)} 个问题")
        for x in problems[:50]:
            print(" -", x)
    return 1 if problems else 0


def _load_model(path, model):
    from pydantic import TypeAdapter
    from fiction2world.shared.utils.jsonio import load_json
    return TypeAdapter(model).validate_python(load_json(path))


def _demo():
    import tempfile
    from fiction2world.pipeline import Pipeline
    sample = """## 雨夜对峙[夜/雨/紧张]
【中景/平视/推镜/4s】
李寒玉：你终于来了。
动作:握紧拳头
【特写/平视/固定/3s】
旁白：寒玉之内，封着上古剑意。
"""
    d = tempfile.mkdtemp()
    md = __import__("os").path.join(d, "demo.md")
    open(md, "w", encoding="utf-8").write(sample)
    pl = Pipeline()
    sc = pl.parse(md, out=d)
    w = pl.world(f"{d}/script.json", out=f"{d}/world_ir.json")
    pl.build(f"{d}/world_ir.json", "mock", None, False, d)
    print(f"demo OK actors={len(w.actors)} cameras={len(w.cameras)} sequences={len(w.sequences)}")
    print("产物目录:", d)
    return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
