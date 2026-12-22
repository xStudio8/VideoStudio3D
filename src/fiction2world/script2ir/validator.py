"""ScriptIR 校验：枚举合法 + 引用完整性（软校验，返回问题列表）。"""

from __future__ import annotations

from fiction2world.shared.ir.script.episode import ScriptIR

VALID_SIZE = {'extreme_close_up', 'close', 'close_up', 'medium_close_up', 'medium',
              'medium_wide', 'wide', 'extreme_wide'}
VALID_MOVE = {'static', 'push_in', 'pull_out', 'pan', 'tilt', 'truck', 'crane',
              'orbit', 'handheld', 'follow', 'zoom'}
VALID_ANGLE = {'eye_level', 'low', 'high', 'dutch', 'over_shoulder', 'bird_eye', 'worm_eye'}
_NARRATION = {'旁白', '画外音'}


def validate(script) -> list[str]:
    """接受 ScriptIR 或 dict（反序列化对 extra 严格，这里退化为 dict 校验）"""
    if not isinstance(script, ScriptIR):
        return _validate_dict(script)
    return _validate(script)


def _validate_dict(d):
    problems = []
    if not isinstance(d, dict):
        return ['ScriptIR 不是对象']
    known = set(d.get('characters', {}))
    known_locs = set(d.get('locations', {}))
    if not d.get('episodes'):
        problems.append('ScriptIR 无 episodes')
    for ep in d.get('episodes', []):
        for s in ep.get('shots', []):
            tag = f"E{ep.get('index')}S{s.get('index')}"
            if s.get('shot_size') and s['shot_size'] not in VALID_SIZE:
                problems.append(f'{tag} shot_size 非法: {s["shot_size"]}')
            if s.get('movement') and s['movement'] not in VALID_MOVE:
                problems.append(f'{tag} movement 非法: {s["movement"]}')
            if s.get('angle') and s['angle'] not in VALID_ANGLE:
                problems.append(f'{tag} angle 非法: {s["angle"]}')
            for c in s.get('characters', []):
                if c not in known and c not in _NARRATION:
                    problems.append(f'{tag} characters 未声明: {c}')
            for x in s.get('dialogues', []):
                if x.get('speaker') not in known | _NARRATION:
                    problems.append(f'{tag} dialogue.speaker 未声明: {x.get("speaker")}')
    return problems


def _validate(script):
    """返回问题列表；空列表即通过。不抛异常，便于产出 _parse_log 供人工复核。"""
    problems: list[str] = []
    known_chars = set(script.characters)
    known_locs = set(script.locations)

    if not script.episodes:
        problems.append('ScriptIR 无 episodes')

    for ei, ep in enumerate(script.episodes):
        if ep.location and ep.location not in known_locs:
            problems.append(f'episodes[{ei}].location 未声明: {ep.location}')
        for shot in ep.shots:
            tag = f'E{ep.index}S{shot.index}'
            if shot.shot_size and shot.shot_size not in VALID_SIZE:
                problems.append(f'{tag} shot_size 非法: {shot.shot_size}')
            if shot.movement and shot.movement not in VALID_MOVE:
                problems.append(f'{tag} movement 非法: {shot.movement}')
            if shot.angle and shot.angle not in VALID_ANGLE:
                problems.append(f'{tag} angle 非法: {shot.angle}')
            if shot.time_range.end < shot.time_range.start:
                problems.append(f'{tag} time_range 负时长')
            for c in shot.characters:
                if c not in known_chars and c not in _NARRATION:
                    problems.append(f'{tag} characters 未声明: {c}')
            for d in shot.dialogues:
                if d.speaker not in known_chars and d.speaker not in _NARRATION:
                    problems.append(f'{tag} dialogue.speaker 未声明: {d.speaker}')
                if not (d.text or '').strip():
                    problems.append(f'{tag} dialogue 空文本')
            for a in shot.actions:
                if a.actor and a.actor not in known_chars and a.actor not in _NARRATION:
                    problems.append(f'{tag} actions[].actor 未声明: {a.actor}')
    return problems


__all__ = ['validate', 'VALID_SIZE', 'VALID_MOVE', 'VALID_ANGLE']
