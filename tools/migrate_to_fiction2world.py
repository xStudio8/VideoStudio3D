#!/usr/bin/env python3
"""把旧 fiction2ue 布局迁移到 fiction2world / src 布局。dry-run 默认开，--apply 才动手。
每步对应设计文档“四、迁移步骤”，建议逐步 git commit。"""
import subprocess, sys, pathlib
STEPS = [
    ("shared → src/fiction2world/shared", ["git","mv","fiction2ue/shared","src/fiction2world/shared"]),
    ("script2IR → script2ir", ["git","mv","fiction2ue/script2IR","src/fiction2world/script2ir"]),
    ("ir2ue → engines/ue", ["git","mv","fiction2ue/ir2ue","src/fiction2world/engines/ue"]),
    ("根 blender/ → engines/blender", ["git","mv","blender","src/fiction2world/engines/blender"]),
    ("根 ue/ → 合并进 engines/ue（先人工确认）", ["git","mv","ue","src/fiction2world/engines/ue_legacy"]),
    ("asset/ → data/asset", ["git","mv","asset","data/asset"]),
    ("fixtures", ["git","mv","fiction2ue/demo_worldIR.json","tests/fixtures/demo_worldIR.json"]),
    ("scripts", ["git","mv","fiction2ue/demo_e2e.py","scripts/demo_e2e.py"]),
]
MAP = {"fiction2ue.shared":"fiction2world.shared","fiction2ue.script2IR":"fiction2world.script2ir",
       "fiction2ue.ir2ue":"fiction2world.engines.ue","fiction2ue":"fiction2world"}
def rewrite_imports(root):
    n=0
    for p in pathlib.Path(root).rglob("*.py"):
        s=p.read_text(encoding="utf-8"); o=s
        for a,b in sorted(MAP.items(), key=lambda kv:-len(kv[0])):
            s=s.replace(f"from {a}",f"from {b}").replace(f"import {a}",f"import {b}")
        if s!=o: p.write_text(s,encoding="utf-8"); n+=1
    return n
if __name__=="__main__":
    apply="--apply" in sys.argv
    for d,cmd in STEPS:
        print(("[apply] " if apply else "[dry] ")+d)
        if apply: subprocess.run(cmd)
    print(f"import 改写文件数(apply 后生效): {rewrite_imports('src') if apply else '预览需 --apply'}")
