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
    p.add_argument("--out", default="out", help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    Pipeline().run(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
