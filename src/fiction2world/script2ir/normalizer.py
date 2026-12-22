"""ScriptIR 归一化：默认值补全、别名归一、时间对齐。

只做“语义层”的补全，不产生任何坐标/引擎信息。
"""

from __future__ import annotations

from fiction2world.shared.ir.common import TimeRange
from fiction2world.shared.ir.script.episode import ScriptIR
from fiction2world.shared.ir.script.shot import ShotIR

from fiction2world.script2ir.loader import norm_angle, norm_move, norm_size

DEFAULT_DURATION_SEC = 4.0
DEFAULT_SHOT_SIZE = '特写'  # 文档：无镜目标签时用【特写】兜底


def normalize(script: ScriptIR) -> ScriptIR:
    for ep in script.episodes:
        cursor = 0.0
        prev: ShotIR | None = None
        for shot in ep.shots:
            _norm_shot(shot, script)
            # 时间补全：有 duration 则顺排；缺失则按缺省秒补
            s, e = shot.time_range.start, shot.time_range.end
            dur = e - s
            if dur <= 0:
                dur = DEFAULT_DURATION_SEC
                s = cursor
                e = cursor + dur
            elif s < cursor - 1e-6:
                # 重叠/乱序：顺延到游标，保留时长
                s = cursor
                e = cursor + dur
            shot.time_range = TimeRange(start=s, end=e)
            cursor = e
            # 跨镜继承：景别缺省继承上一镜；位置/时间缺省继承场
            if not shot.shot_size and prev and prev.shot_size:
                shot.shot_size = prev.shot_size
            if not shot.location:
                shot.location = ep.location or (list(script.locations)[0] if script.locations else None)
            if not shot.time_of_day:
                shot.time_of_day = ep.time_of_day
            if not shot.mood:
                loc = script.locations.get(shot.location or '', {}) or {}
                shot.mood = loc.get('mood')
            # 角色表补全
            for c in shot.characters:
                if c not in script.characters and c not in ('旁白', '画外音'):
                    script.characters[c] = {'asset': c}
            for d in shot.dialogues:
                if d.speaker not in ('旁白', '画外音') and d.speaker not in script.characters:
                    script.characters[d.speaker] = {'asset': d.speaker}
            if not shot.characters and shot.dialogues:
                shot.characters.append(shot.dialogues[0].speaker)
            prev = shot
    return script


def _norm_shot(shot: ShotIR, script: ScriptIR) -> None:
    size = norm_size(shot.shot_size or '')
    if not size:
        # 从描述关键字兜底
        desc = shot.description or ''
        for kw in ('极端特写', '大特写', '特写', '中近景', '中全景', '中景', '全景', '大远景', '远景'):
            if kw in desc:
                size = norm_size(kw)
                break
    shot.shot_size = size or DEFAULT_SHOT_SIZE
    if shot.movement is not None:
        shot.movement = norm_move(shot.movement) or shot.movement
    if shot.angle is not None:
        shot.angle = norm_angle(shot.angle) or shot.angle
    else:
        shot.angle = 'eye_level'


__all__ = ['normalize', 'DEFAULT_DURATION_SEC']
