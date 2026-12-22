"""ScriptIR 校验：枚举合法 + 引用完整。"""
from __future__ import annotations
from fiction2world.shared.ir.script.episode import ScriptIR
from fiction2world.script2ir.enums import enum_values

_ENUM_OK = {k: set(v) for k, v in {
    "shot_size": enum_values("shot_size"), "camera_move": enum_values("camera_move"),
    "mood": enum_values("mood"), "weather": enum_values("weather"),
    "time_of_day": enum_values("time_of_day")}.items()}


def validate(script: ScriptIR) -> list[str]:
    problems: list[str] = []
    known = set(script.characters.keys())
    for ep in script.episodes:
        for sh in ep.shots:
            tag = f"E{ep.index}S{sh.index}"
            for attr, kind in (("shot_size", "shot_size"), ("movement", "camera_move"),
                               ("mood", "mood"), ("time_of_day", "time_of_day")):
                v = getattr(sh, attr, None)
                if v and v not in _ENUM_OK[kind]:
                    problems.append(f"{tag}: {attr}={v!r} 非规范枚举值")
            if sh.time_range.duration <= 0:
                problems.append(f"{tag}: 时长非正 ({sh.time_range.duration})")
            for c in sh.characters:
                if known and c not in known:
                    problems.append(f"{tag}: characters 引用未登记角色 {c!r}")
            for d in sh.dialogues:
                if d.speaker and d.speaker != "旁白" and known and d.speaker not in known:
                    problems.append(f"{tag}: dialogue.speaker 未登记 {d.speaker!r}")
    return problems
