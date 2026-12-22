"""小说 / 剧本 markdown → ScriptIR。

解析规则集中在正则表 + 别名表，新增一种剧本写法只改这张表，不动主流程。
低置信度片段记入 _parse_log.json 供人工复核，不阻断流程。

支持的写法（对应设计文档第 6 节）：
    ## 场景名[时间/天气/情绪]      分场
    【景别/机位角/运镜/时长秒】     镜头标签
    角色名：台词                   对白
    动作:xxx  移动:xxx  情绪:xxx    动作
    站位:角色=left,...             站位
    队形:confront                  队形
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fiction2world.shared.ir.common import TimeRange
from fiction2world.shared.ir.script.action import ActionIR
from fiction2world.shared.ir.script.dialogue import DialogueIR
from fiction2world.shared.ir.script.episode import EpisodeIR, ScriptIR
from fiction2world.shared.ir.script.shot import ShotIR

from fiction2world.script2ir.loader import norm_angle, norm_move, norm_size

# --------------------------------------------------------------------------
# 正则表：新增写法只改这里
# --------------------------------------------------------------------------

_SCENE_RE = re.compile(r'^#{1,3}\s*(?:场景|场|Scene)\s*[:：]?\s*(?P<title>[^\[\【\n]+?)\s*(?:[\[【](?P<tags>[^\]】]+)[\]】])?\s*$')
_SCENE_LOOSE_RE = re.compile(r'^#{1,3}\s+(?P<title>[^\[\【\n]+?)\s*(?:[\[【](?P<tags>[^\]】]+)[\]】])?\s*$')

# 镜头标签：【远景/平视/推镜/3s】
_SHOT_TAG_RE = re.compile(r'【\s*(?P<body>[^】]+?)\s*】')
# 画面行标记：【画面·无配音仅环境音】/【旁白·慢速清晰·同步字幕】
_FRAME_MARK_RE = re.compile(r'【\s*(?:画面|旁白|画外音)[^】]*?】\s*')

_SPEAK_RE = re.compile(r'^\s*(?P<who>[^\s:：]{1,12})\s*[：:]\s*(?P<text>.+)$')
_ACT_RE = re.compile(r'^\s*(?:动作|act)\s*[:：]\s*(?P<v>.+)$', re.I)
_MOVE_RE = re.compile(r'^\s*(?:移动|走位|move)\s*[:：]\s*(?P<v>.+)$', re.I)
_EMO_RE = re.compile(r'^\s*(?:情绪|emotion)\s*[:：]\s*(?P<v>.+)$', re.I)
_POS_RE = re.compile(r'^\s*(?:站位|position)\s*[:：]\s*(?P<v>.+)$', re.I)
_FORM_RE = re.compile(r'^\s*(?:队形|formation)\s*[:：]\s*(?P<v>.+)$', re.I)
_DUR_RE = re.compile(r'@duration\s*[:：]\s*(?P<v>[\d.]+)', re.I)

# 行首景别兜底："远景：xxx"
_HEAD_SIZE_RE = re.compile(r'^\s*(?P<size>远景|全景|中全景|中景|中近景|特写|大远景)\s*[：:]\s*(?P<rest>.*)$')
_HEAD_MOVE_RE = re.compile(r'^\s*(?P<move>推镜|拉镜|摇镜|移镜|跟镜|环绕|升降|推|拉|摇|移|跟)\s*[：:]\s*(?P<rest>.*)$')

_TIME_ALIAS = {'日': 'day', '白天': 'day', '夜': 'night', '夜景': 'night', '凌晨': 'night',
               '黄昏': 'dusk', '傍晚': 'dusk', '清晨': 'dawn', '早晨': 'dawn'}
_WEATHER_ALIAS = {'晴': 'clear', '雨': 'rain', '下雨': 'rain', '雪': 'fog', '雪天': 'fog',
                  '阴': 'overcast', '阴天': 'overcast', '雾': 'fog', '风雪': 'fog'}
_MOOD_ALIAS = {'紧张': 'tense', '悬疑': 'suspense', '温馨': 'warm', '温暖': 'warm',
               '平静': 'calm', '悲伤': 'sad', '愤怒': 'tense', '冷': 'sad', '冷峻': 'sad'}

_NARRATION = {'旁白', '画外音', 'os', 'vo'}


def _parse_tags(body: str) -> dict[str, str]:
    """'夜/雨/紧张' 或 'time=23/weather=rain' → {time, weather, mood}。"""
    out: dict[str, str] = {}
    if not body:
        return out
    parts = re.split(r'[/／|]', body.strip())
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if '=' in p:
            k, v = p.split('=', 1)
            out[k.strip().lower()] = v.strip()
            continue
        low = p.lower()
        if low in _TIME_ALIAS:
            out['time_of_day'] = _TIME_ALIAS[low]
        elif low in _WEATHER_ALIAS:
            out['weather'] = _WEATHER_ALIAS[low]
        elif low in _MOOD_ALIAS:
            out['mood'] = _MOOD_ALIAS[low]
        elif norm_size(p):
            out.setdefault('shot_size', norm_size(p) or '')
        elif norm_angle(p):
            out.setdefault('angle', norm_angle(p) or '')
        elif norm_move(p):
            out.setdefault('movement', norm_move(p) or '')
        else:
            out.setdefault('_extra', p)
    return {k: v for k, v in out.items() if v and not k.startswith('_')}


def _split_size_tag(body: str) -> dict[str, str]:
    """'远景/平视/推镜/3s' → {shot_size, angle, movement, duration_sec}。"""
    out: dict[str, str] = {}
    for p in re.split(r'[/／|]', body):
        p = p.strip()
        if not p:
            continue
        m = re.match(r'^(?P<n>[\d.]+)\s*(?:s|秒|sec)?$', p, re.I)
        if m:
            out['duration_sec'] = m.group('n')
            continue
        s = norm_size(p)
        if s and 'shot_size' not in out:
            out['shot_size'] = s
            continue
        a = norm_angle(p)
        if a and 'angle' not in out:
            out['angle'] = a
            continue
        mv = norm_move(p)
        if mv and 'movement' not in out:
            out['movement'] = mv
    return out


# --------------------------------------------------------------------------
# 主解析
# --------------------------------------------------------------------------


def parse_script(text: str, title: str = '') -> ScriptIR:
    """markdown 文本 → ScriptIR。"""
    lines = text.splitlines()
    script = ScriptIR(title=title or _guess_title(lines))
    log: list[dict[str, Any]] = []

    ep = EpisodeIR(index=1)
    shot: ShotIR | None = None
    shot_idx = 0
    cur_location: str | None = None
    pending_pos: str | None = None
    pending_form: str | None = None
    sec_cursor = 0.0

    def flush():
        nonlocal shot
        if shot is not None:
            ep.shots.append(shot)
            shot = None

    def new_shot(**kw):
        nonlocal shot, shot_idx
        flush()
        s = ShotIR(index=shot_idx, **kw)
        if cur_location:
            s.location = cur_location
        shot_idx += 1
        shot = s

    for ln, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue

        # ---- 分场 ----
        m = _SCENE_RE.match(line) or _SCENE_LOOSE_RE.match(line)
        if m and (line.startswith('#')):
            flush()
            title_s = (m.group('title') or '').strip()
            tags = _parse_tags(m.group('body') if False else m.group('tags') or '')
            cur_location = title_s or cur_location
            key = title_s or f'场景{len(script.locations)+1}'
            script.locations[key] = {k: v for k, v in tags.items()
                                     if k in ('time_of_day', 'weather', 'mood')}
            if 'mood' in tags:
                ep.location = key
            continue

        # ---- 全局 duration ----
        md = _DUR_RE.search(line)
        if md and len(line) <= 20:
            if shot is not None:
                shot.time_range = TimeRange(start=sec_cursor, end=sec_cursor + float(md.group('v')))
                sec_cursor = shot.time_range.end
            continue

        # ---- 镜头标签 ----
        mt = _SHOT_TAG_RE.search(line)
        if mt and not _FRAME_MARK_RE.match(line):
            kv = _split_size_tag(mt.group('body'))
            if kv:
                dur = float(kv.pop('duration_sec', 0) or 0)
                new_shot(**kv, time_range=TimeRange(start=sec_cursor, end=sec_cursor + dur) if dur else TimeRange())
                if dur:
                    sec_cursor += dur
                rest = _SHOT_TAG_RE.sub('', line).strip()
                if rest:
                    _absorb_desc(shot, rest)
                continue

        # ---- 控制行 ----
        m = _FORM_RE.match(line)
        if m:
            pending_form = m.group('v').strip()
            if shot is not None:
                shot.description = (shot.description + f' 队形:{pending_form}').strip()
            continue
        m = _POS_RE.match(line)
        if m:
            pending_pos = m.group('v').strip()
            if shot is not None:
                shot.description = (shot.description + f' 站位:{pending_pos}').strip()
            continue

        if shot is None:
            new_shot()

        # ---- 动作 / 情绪 / 移动 ----
        m = _ACT_RE.match(line)
        if m:
            shot.actions.append(ActionIR(actor=_current_actor(shot), action=m.group('v').strip(),
                                         action_kind='gesture'))
            continue
        m = _MOVE_RE.match(line)
        if m:
            shot.actions.append(ActionIR(actor=_current_actor(shot), action=m.group('v').strip(),
                                         action_kind='move'))
            continue
        m = _EMO_RE.match(line)
        if m:
            if shot.characters:
                shot.mood = m.group('v').strip()
            continue

        # ---- 去掉画面/旁白标记 ----
        body = _FRAME_MARK_RE.sub('', line).strip()
        if not body:
            continue

        # ---- 行首景别/运镜 ----
        mh = _HEAD_SIZE_RE.match(body)
        if mh:
            if not shot.shot_size:
                shot.shot_size = mh.group('size')
            body = mh.group('rest').strip()
        mh = _HEAD_MOVE_RE.match(body)
        if mh:
            if not shot.movement or shot.movement == '固定':
                shot.movement = norm_move(mh.group('move')) or mh.group('move')
            body = mh.group('rest').strip()

        # ---- 旁白 ----
        if body.startswith('旁白') or body.startswith('画外音'):
            txt = re.sub(r'^(?:旁白|画外音)\s*[：:]\s*', '', body)
            shot.dialogues.append(DialogueIR(speaker='旁白', text=txt.strip()))
            _ensure_char(script, shot, '旁白')
            continue

        # ---- 对白 ----
        ms = _SPEAK_RE.match(body)
        if ms and not body.startswith('【'):
            who = ms.group('who').strip()
            txt = ms.group('text').strip()
            if who.lower() in _NARRATION:
                shot.dialogues.append(DialogueIR(speaker='旁白', text=txt))
                _ensure_char(script, shot, '旁白')
            else:
                shot.dialogues.append(DialogueIR(speaker=who, text=txt))
                _ensure_char(script, shot, who)
            continue

        # ---- 其余当画面描述 ----
        _absorb_desc(shot, body)

    flush()
    if ep.shots:
        script.episodes.append(ep)

    if log:
        _write_log(script, log)
    return script


def _absorb_desc(shot: ShotIR, text: str) -> None:
    text = text.strip()
    if not text:
        return
    shot.description = (shot.description + ' ' + text).strip() if shot.description else text
    # 从描述里认角色提及（"李寒玉踏上冰阶"）
    for name in re.findall(r'[\u4e00-\u9fa5]{2,4}(?=踏上|走进|推|站|坐|望|看|说|道|转身|抬头)', text):
        if name not in shot.characters and name not in _NARRATION:
            shot.characters.append(name)


def _ensure_char(script: ScriptIR, shot: ShotIR, name: str) -> None:
    if name not in shot.characters:
        shot.characters.append(name)
    if name not in script.characters and name not in _NARRATION:
        script.characters[name] = {'asset': name}


def _current_actor(shot: ShotIR) -> str:
    return shot.characters[0] if shot.characters else ''


def _guess_title(lines: list[str]) -> str:
    for ln in lines[:20]:
        s = ln.strip().lstrip('#').strip()
        if s and not s.startswith('[') and len(s) <= 30:
            return s
    return ''


def _write_log(script: ScriptIR, log: list[dict[str, Any]]) -> None:
    try:
        from fiction2world.shared.utils.jsonio import dump_json
        dump_json({'items': log}, Path('out/_parse_log.json'), stable=True)
    except Exception:  # noqa: BLE001 - 日志失败不阻断
        pass


def parse(text_or_script: Any, title: str = '') -> ScriptIR:
    """pipeline 调用入口：已是 ScriptIR 原样返回，字符串按 markdown 解析。"""
    if isinstance(text_or_script, ScriptIR):
        return text_or_script
    if isinstance(text_or_script, Path):
        return parse_script(text_or_script.read_text(encoding='utf-8'),
                            title=title or text_or_script.stem)
    return parse_script(str(text_or_script), title=title)
