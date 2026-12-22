"""ScriptIR 归一化：补默认、时间顺排、空字段清理。"""
from __future__ import annotations
from fiction2world.shared.ir.script.episode import ScriptIR


def normalize(script: ScriptIR) -> ScriptIR:
    for ep in script.episodes:
        shots = sorted(ep.shots, key=lambda s: (s.time_range.start, s.index))
        cursor = 0.0
        for sh in shots:
            if sh.time_range.duration <= 0:
                sh.time_range.end = sh.time_range.start + 3.0
            if sh.time_range.start < cursor - 1e-6:
                sh.time_range.start = cursor
                sh.time_range.end = cursor + max(sh.time_range.duration, 3.0)
            cursor = sh.time_range.end
        ep.shots = shots
        if not ep.characters:
            seen: list[str] = []
            for sh in shots:
                for c in sh.characters:
                    if c not in seen:
                        seen.append(c)
            ep.characters = seen
    return script
