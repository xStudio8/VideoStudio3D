"""加载剧本源：真实 parsed 目录 / ScriptIR JSON / 小说 markdown。

支持三种输入（load_source 自动判别）：
    1. data/parsed/<剧名>/      真实导出结构：project.json + episodes/E01-episode.json
                                + shots/E01-Fxx.json + characters/ + scenes/ + props/ + assets/
    2. *.json                   已是 ScriptIR（或裸 shots 列表）
    3. *.md / 目录含 *.md       小说原稿，交给 parser 解析

真实 parsed 结构的字段口径（与 ScriptIR 不同，这里负责适配）：
    shots[].cuts[].size        -> ShotIR.shot_size   "wide"/"medium"/"extreme_close"
    shots[].cuts[].camera      -> ShotIR.movement    "Static Shot"/"推镜"
    shots[].cuts[].seconds     -> TimeRange          秒（浮点）
    shots[].dialogues[].speaker_id -> DialogueIR.speaker
    episodes[].name            -> "第一集 开洞"
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fiction2world.shared.ir.common import TimeRange
from fiction2world.shared.ir.script.dialogue import DialogueIR
from fiction2world.shared.ir.script.episode import EpisodeIR, ScriptIR
from fiction2world.shared.ir.script.shot import ShotIR

# --------------------------------------------------------------------------
# 枚举归一：真实导出用英文/混合写法，ScriptIR 内部用中文语义
# --------------------------------------------------------------------------

_SIZE_ALIAS: dict[str, str] = {
    "extreme_close_up": "特写", "extreme_close": "特写", "close_up": "特写",
    "big_close_up": "特写", "ecu": "特写", "cu": "特写",
    "medium_close_up": "中近景", "mcu": "中近景",
    "medium": "中景", "medium_shot": "中景", "ms": "中景",
    "medium_wide": "中全景", "mws": "中全景",
    "wide": "全景", "wide_shot": "全景", "full": "全景", "fs": "全景",
    "extreme_wide": "远景", "extreme_long": "远景", "els": "远景", "long": "远景",
    # 中文直通
    "特写": "特写", "中近景": "中近景", "中景": "中景",
    "中全景": "中全景", "全景": "全景", "远景": "远景", "大远景": "远景",
}

_MOVE_ALIAS: dict[str, str] = {
    "static shot": "固定", "static": "固定", "固定镜头": "固定", "固定": "固定",
    "push_in": "推", "推镜": "推", "推": "推", "dolly in": "推",
    "pull_out": "拉", "拉镜": "拉", "拉": "拉", "dolly out": "拉",
    "pan": "摇", "摇镜": "摇", "摇": "摇",
    "tilt": "俯仰", "tilt up": "俯仰", "tilt down": "俯仰",
    "truck": "移", "移镜": "移", "移动": "移",
    "crane": "升降", "升降镜": "升降",
    "orbit": "环绕", "环绕": "环绕", "绕": "环绕",
    "handheld": "手持", "手持": "手持", "follow": "跟", "跟镜": "跟",
}

_ANGLE_ALIAS: dict[str, str] = {
    "eye level": "平视", "eye_level": "平视", "平视": "平视",
    "low angle": "仰拍", "low": "仰拍", "仰拍": "仰拍",
    "high angle": "俯拍", "high": "俯拍", "俯拍": "俯拍",
    "dutch angle": "倾斜", "dutch": "倾斜", "倾斜": "倾斜",
    "over shoulder": "过肩", "over_shoulder": "过肩", "过肩": "过肩",
}

# 台词行首标记 -> (是否旁白, 语义)
_SPEAKER_MARK = {"旁白": "narration", "画外音": "voiceover", "os": "voiceover"}

# 中文/英文别名 -> ScriptIR 规范英文枚举（validator/ir2world 以英文为准）
_SIZE_CANON = {'远景': 'wide', '大远景': 'extreme_wide', '全景': 'wide', '中全景': 'medium_wide',
               '中景': 'medium', '中近景': 'medium_close_up', '特写': 'close_up',
               '大特写': 'extreme_close_up', '极端特写': 'extreme_close_up',
               'ecu': 'extreme_close_up', 'cu': 'close_up', 'mcu': 'medium_close_up',
               'ms': 'medium', 'mws': 'medium_wide', 'ws': 'wide', 'els': 'extreme_wide',
               'wide': 'wide', 'extreme_wide': 'extreme_wide', 'medium_wide': 'medium_wide',
               'medium': 'medium', 'close': 'close_up', 'medium_close_up': 'medium_close_up',
               'close_up': 'close_up', 'extreme_close_up': 'extreme_close_up'}
_MOVE_CANON = {'固定': 'static', '静态': 'static', '推': 'push_in', '推镜': 'push_in', '推近': 'push_in',
               '拉': 'pull_out', '拉镜': 'pull_out', '拉远': 'pull_out', '摇': 'pan', '摇镜': 'pan',
               '移': 'truck', '移镜': 'truck', '跟': 'follow', '跟镜': 'follow', '跟拍': 'follow',
               '环绕': 'orbit', '环摇': 'orbit', '升降': 'crane', '摇臂': 'crane', '手持': 'handheld',
               '变焦': 'zoom', '推拉': 'zoom',
               'static': 'static', 'push_in': 'push_in', 'pull_out': 'pull_out', 'pan': 'pan',
               'tilt': 'tilt', 'truck': 'truck', 'crane': 'crane', 'orbit': 'orbit',
               'handheld': 'handheld', 'follow': 'follow', 'zoom': 'zoom'}
_ANGLE_CANON = {'平视': 'eye_level', '平角': 'eye_level', '仰': 'low', '仰拍': 'low', '仰视': 'low',
                '俯': 'high', '俯拍': 'high', '俯视': 'high', '倾斜': 'dutch', '斜角': 'dutch',
                '荷兰角': 'dutch', '过肩': 'over_shoulder', '鸟瞰': 'bird_eye', '顶视': 'bird_eye',
                '蚁视': 'worm_eye',
                'eye_level': 'eye_level', 'low': 'low', 'high': 'high', 'dutch': 'dutch',
                'over_shoulder': 'over_shoulder', 'bird_eye': 'bird_eye', 'worm_eye': 'worm_eye'}


def canon_size(v): return _SIZE_CANON.get((v or '').strip(), v)
def canon_move(v): return _MOVE_CANON.get((v or '').strip(), v)
def canon_angle(v): return _ANGLE_CANON.get((v or '').strip(), v)



_TICK_RESOLUTION = 240  # 与 timebase.TICK_RESOLUTION 一致；此处只做秒->tick 粗算


def norm_size(v: str | None) -> str | None:
    if not v:
        return None
    r = _SIZE_ALIAS.get(v.strip().lower(), _SIZE_ALIAS.get(v.strip(), v.strip())); return _SIZE_CANON.get(r, r)


def norm_move(v: str | None) -> str | None:
    if not v:
        return None
    r = _MOVE_ALIAS.get(v.strip().lower(), _MOVE_ALIAS.get(v.strip(), v.strip())); return _MOVE_CANON.get(r, r)


def norm_angle(v: str | None) -> str | None:
    if not v:
        return None
    r = _ANGLE_ALIAS.get(v.strip().lower(), _ANGLE_ALIAS.get(v.strip(), v.strip())); return _ANGLE_CANON.get(r, r)


# --------------------------------------------------------------------------
# 判别输入类型
# --------------------------------------------------------------------------


def is_parsed_dir(path: Path) -> bool:
    """真实 parsed 项目目录：含 project.json 或 episodes/。"""
    if not path.is_dir():
        return False
    return (path / "project.json").is_file() or (path / "episodes").is_dir()


def _read_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# parsed 目录 -> ScriptIR
# --------------------------------------------------------------------------


def _seconds_to_ticks(sec: float | int | None) -> int:
    if not sec or sec <= 0:
        return 0
    return max(1, round(float(sec) * _TICK_RESOLUTION))


def _cut_to_shot(cut: dict, idx: int, ep_shot_id: str) -> ShotIR:
    """一条 cut 成一个 ShotIR。真实导出里一个 shot 可含多条 cut。"""
    size = norm_size(cut.get("size"))
    move = norm_move(cut.get("camera"))
    sec = cut.get("seconds")
    ticks = _seconds_to_ticks(sec)
    text = (cut.get("shot") or "").strip()
    shot = ShotIR(
        id=f"{ep_shot_id}_c{idx:02d}",
        index=idx,
        time_range=TimeRange(start=0.0, end=float(sec)) if sec else TimeRange(),
        shot_size=size,
        movement=move,
        description=text,
    )
    # 从画面描述里捞景别/运镜兜底（描述常写成 "远景：..." / "推镜：..."）
    if not shot.shot_size or not shot.movement:
        _fill_from_text(shot, text)
    # 台词：cut 通过 dialogue_ref 指向 shot.dialogues
    dref = cut.get("dialogue_ref")
    if dref:
        for d in cut.get("_dialogues") or []:
            if d.get("id") == dref:
                shot.dialogues.append(_to_dialogue_ir(d))
    return shot


def _fill_from_text(shot: ShotIR, text: str) -> None:
    """从 '远景：xxx' / '推镜：xxx' 这类行首标记补全语义。"""
    if not text:
        return
    head = text.split("：", 1)[0].strip() if "：" in text else ""
    if not shot.shot_size:
        s = norm_size(head)
        if s:
            shot.shot_size = s
    if not shot.movement:
        m = norm_move(head)
        if m and m != "固定":
            shot.movement = m


def _to_dialogue_ir(d: dict) -> DialogueIR:
    speaker = d.get("speaker_id") or d.get("speaker") or "旁白"
    text = d.get("text") or ""
    dl = DialogueIR(speaker=speaker, text=text)
    # 旁白/画外音标记进 emotion 之外的语义位：用 subtitle 控制是否出字幕
    if speaker.strip().lower() in _SPEAKER_MARK:
        dl.subtitle = True
    return dl


def load_parsed_dir(path: Path) -> ScriptIR:
    """把 data/parsed/<剧名>/ 真实导出结构读成 ScriptIR。"""
    project = _read_json(path / "project.json") if (path / "project.json").is_file() else {}
    proj = project.get("project") or {}
    title = proj.get("title") or project.get("source") or path.name

    # ---- 角色 / 场景 / 道具 ----
    characters: dict[str, dict] = {}
    cdir = path / "characters"
    if cdir.is_dir():
        for f in sorted(cdir.glob("*.json")):
            raw = _read_json(f)
            name = raw.get("name") or raw.get("id")
            if name:
                characters[str(name)] = {
                    "asset": raw.get("asset") or raw.get("name") or name,
                    "asset_type": raw.get("asset_type"),
                    "raw_id": raw.get("id"),
                }
    locations: dict[str, dict] = {}
    for sub in ("scenes", "props", "assets"):
        d = path / sub
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            raw = _read_json(f)
            name = raw.get("name") or raw.get("id")
            if name:
                locations[str(name)] = {
                    "kind": sub.rstrip("s"),
                    "asset_type": raw.get("asset_type"),
                    "raw_id": raw.get("id"),
                }

    # ---- 集 / 镜头 ----
    episodes: list[EpisodeIR] = []
    edir = path / "episodes"
    shdir = path / "shots"
    ep_files = sorted(edir.glob("*.json")) if edir.is_dir() else []
    if ep_files:
        for ef in ep_files:
            raw = _read_json(ef)
            ep_idx = raw.get("ep") or len(episodes) + 1
            ep = EpisodeIR(index=int(ep_idx), title=raw.get("name") or "")
            shots_out: list[ShotIR] = []
            for si, seg in enumerate(raw.get("segments") or []):
                shots_out.extend(_segment_to_shots(seg, si))
            ep.shots = sorted(shots_out, key=lambda s: s.index)
            episodes.append(ep)
    elif shdir.is_dir():
        # 没有 episodes/ 时退化为：所有 shots 归为一集
        ep = EpisodeIR(index=1)
        shots_out = []
        for si, sf in enumerate(sorted(shdir.glob("*.json"))):
            raw = _read_json(sf)
            shots_out.extend(_segment_to_shots(raw, si))
        ep.shots = sorted(shots_out, key=lambda s: s.index)
        episodes.append(ep)

    return ScriptIR(
        title=str(title),
        characters=characters,
        locations=locations,
        episodes=episodes,
    )


def _segment_to_shots(seg: dict, si: int) -> list[ShotIR]:
    """一个 segment（=一集里的一个分镜段）展开成若干 ShotIR（按 cuts）。"""
    seg_id = seg.get("id") or f"seg{si:03d}"
    dialogues = seg.get("dialogues") or []
    cuts = seg.get("cuts") or []
    out: list[ShotIR] = []
    if not cuts:
        sh = ShotIR(index=si, id=seg_id,
                    time_range=TimeRange(end=float(seg["duration_sec"]))
                    if seg.get("duration_sec") else TimeRange())
        sh.description = seg.get("text") or ""
        _fill_from_text(sh, sh.description)
        sh.dialogues = [_to_dialogue_ir(d) for d in dialogues]
        out.append(sh)
        return out
    for ci, cut in enumerate(cuts):
        cut = dict(cut)
        cut["_dialogues"] = dialogues
        out.append(_cut_to_shot(cut, ci, seg_id))
    return out


# --------------------------------------------------------------------------
# ScriptIR JSON / markdown
# --------------------------------------------------------------------------


def load_script_json(path: Path) -> ScriptIR:
    """读已是 ScriptIR 的 JSON。容忍顶层包了一层 {"script": {...}}。"""
    raw = _read_json(path)
    if isinstance(raw, dict) and "script" in raw and "episodes" not in raw:
        raw = raw["script"]
    if isinstance(raw, list):
        # 裸 shots 列表
        shots = [ShotIR(**s) if isinstance(s, dict) else s for s in raw]
        return ScriptIR(title=path.stem, episodes=[EpisodeIR(index=1, shots=shots)])
    return ScriptIR(**raw)


def load_source(input_path: str | Path) -> ScriptIR:
    """统一入口：parsed 目录 / ScriptIR JSON / markdown 原稿。"""
    p = Path(input_path)
    if not p.exists():
        raise FileNotFoundError(f"输入不存在: {input_path}")
    if is_parsed_dir(p):
        return load_parsed_dir(p)
    if p.suffix.lower() == ".json":
        return load_script_json(p)
    if p.suffix.lower() in {".md", ".markdown", ".txt"}:
        from fiction2world.script2ir.parser import parse_script
        return parse_script(p.read_text(encoding="utf-8"), title=p.stem)
    if p.is_dir():
        mds = sorted(p.glob("*.md"))
        if mds:
            from fiction2world.script2ir.parser import parse_script
            return parse_script(mds[0].read_text(encoding="utf-8"), title=p.name)
        # 目录里没 md：试当 parsed 结构读
        return load_parsed_dir(p)
    raise ValueError(f"无法识别的输入: {input_path}")
