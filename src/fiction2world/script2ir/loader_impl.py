"""printfilm 工程 → ScriptIR 加载器。

这是管线的硬阻塞点：printfilm 导出的是「剪辑工程」结构
（project.json + episodes/ + shots/ + characters/ + scenes/ + props/ + assets/），
字段是 cuts[]/size/camera/text，与 ScriptIR（episodes/shots/characters）不同构。

本模块做三件事：
  1. 识别 printfilm 目录约定，读出 project / characters / scenes / props / shots
  2. 把 cuts[] 拆成 ShotIR，text 里的 @duration / 【画面·】/【旁白·】/景别前缀 抽出结构化字段
  3. 枚举归一化（英文规范 + printfilm 取值 + 中文别名），查不到记 WARNING 不静默降级

设计约束：
  - 只读 world 命名空间（若存在），不写回 printfilm 文件
  - 枚举落空、引用悬空一律进 issues，由调用方决定 warn 还是 raise
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from fiction2world.shared.ir.common import TimeRange
from fiction2world.shared.ir.script.action import ActionIR
from fiction2world.shared.ir.script.dialogue import DialogueIR
from fiction2world.shared.ir.script.episode import EpisodeIR, ScriptIR
from fiction2world.shared.ir.script.shot import ShotIR
from fiction2world.script2ir.enums import norm_enum

# --- text 标记正则（文档第 6 章正则表） ------------------------------------

_RE_DURATION = re.compile(r"@duration\s*:\s*([0-9.]+)")
_RE_BLOCK = re.compile(r"【([^】]*?)】\s*(?:([^：:]*?)[：:])?\s*(.*)")
_RE_SIZE_PREFIX = re.compile(
    r"^\s*(大特写|特写|近景|中近景|中景|中全景|全景|远景|大远景|过肩|双人"
    r"|extreme_close_up|close_up|medium_close_up|medium|medium_wide|wide|extreme_wide)\s*[：:]\s*"
)
_RE_MOVE_PREFIX = re.compile(
    r"^\s*(推镜|拉镜|摇镜|移镜|升降|环绕|跟拍|固定"
    r"|dolly_in|dolly_out|pan_left|pan_right|orbit|handheld)\s*[：:]\s*"
)
_RE_SPEAKER = re.compile(r"^\s*([^：:]{1,24})[：:]\s*(.*)$")
# 【旁白·慢速清晰·同步字幕】 → kind=旁白, mods=[慢速清晰, 同步字幕]
_RE_TAG_KIND = re.compile(r"^([^·•,，]+)")


@dataclass
class LoadIssues:
    """解析期收集的问题。不抛异常，交调用方决定处置。"""

    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def as_dict(self) -> dict:
        return {"warnings": self.warnings, "errors": self.errors}

    def __bool__(self) -> bool:
        return bool(self.warnings or self.errors)


@dataclass
class LoadResult:
    script: ScriptIR
    issues: LoadIssues
    # printfilm 侧信息，供 world 层与绑定表使用
    assets: dict[str, dict] = field(default_factory=dict)
    scenes: dict[int, dict] = field(default_factory=dict)
    props: dict[int, dict] = field(default_factory=dict)
    project: dict = field(default_factory=dict)
    world_blocks: dict[str, dict] = field(default_factory=dict)


# --- 基础 IO ---------------------------------------------------------------

def _read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _iter_json(d: Path) -> Iterable[Path]:
    if not d.is_dir():
        return
    for p in sorted(d.glob("*.json")):
        if p.name.startswith("_"):
            continue
        yield p


# --- text 解析 -------------------------------------------------------------

def parse_text_block(text: str) -> dict:
    """拆 printfilm 的 text 字段。

    输入示例：
        @duration:3
        【画面·无配音仅环境音】远景：寒玉洞府矗立在雪山之巅。
        【旁白·慢速清晰·同步字幕】旁白：传说，寒玉之内封着上古剑意。

    返回：
        {duration_s, shots:[{kind, mods, size, move, text}], narrations:[...]}
    """
    out: dict[str, Any] = {"duration_s": None, "shots": [], "narrations": []}
    if not text:
        return out

    m = _RE_DURATION.search(text)
    if m:
        try:
            out["duration_s"] = float(m.group(1))
        except ValueError:
            pass

    body = _RE_DURATION.sub("", text)
    for line in [ln.strip() for ln in body.splitlines() if ln.strip()]:
        bm = _RE_BLOCK.match(line)
        if not bm:
            out["shots"].append({"kind": "画面", "mods": [], "text": line})
            continue
        head, speaker, rest = bm.group(1), (bm.group(2) or "").strip(), (bm.group(3) or "").strip()
        km = _RE_TAG_KIND.match(head)
        kind = km.group(1) if km else head
        mods = [s for s in re.split(r"[·•,，]", head)][1:] if "·" in head or "•" in head else []
        rest = rest or speaker
        speaker = speaker if speaker and speaker != kind else ""

        # 景别 / 运镜 前缀
        size = None
        sm = _RE_SIZE_PREFIX.match(rest)
        if sm:
            size = sm.group(1)
            rest = rest[sm.end():]
        mm = _RE_MOVE_PREFIX.match(rest)
        move = None
        if mm:
            move = mm.group(1)
            rest = rest[mm.end():]

        item = {"kind": kind, "mods": mods, "size": size, "move": move,
                "speaker": speaker, "text": rest.strip()}
        if kind in ("旁白", "对白", "台词", "对话") or speaker == "旁白":
            out["narrations"].append(item)
        else:
            out["shots"].append(item)
    return out


def _size_from_text(text: str) -> str | None:
    """从画面描述里兜底抓景别关键字（无【】标签时用）。"""
    if not text:
        return None
    m = _RE_SIZE_PREFIX.search(text.lstrip())
    if m:
        return m.group(1)
    for kw in ("大特写", "特写", "近景", "中近景", "中景", "中全景", "全景", "远景", "大远景"):
        if kw in text:
            return kw
    return None


# --- 主加载 ----------------------------------------------------------------

def load_printfilm_project(root: str | Path, *, strict_enums: bool = False) -> LoadResult:
    """读 printfilm 项目目录 → LoadResult(script=ScriptIR, ...)。

    root: 形如 data/parsed/寒玉洞府
    """
    root = Path(root)
    issues = LoadIssues()

    project = _read_json(root / "project.json") if (root / "project.json").is_dir() is False and \
        (root / "project.json").exists() else {}

    # --- 角色 / 场景 / 道具（printfilm 是 {id, name, asset_type, cover, derive_id}）
    characters: dict[str, dict] = {}
    for p in _iter_json(root / "characters"):
        d = _read_json(p)
        key = f"char_{d.get('id', p.stem)}"
        characters[d.get("name", key)] = {
            "asset": key, "id": d.get("id"), "name": d.get("name"),
            "asset_type": d.get("asset_type"), "cover": d.get("cover", ""),
            "derive_id": d.get("derive_id"),
        }

    scenes: dict[int, dict] = {}
    for p in _iter_json(root / "scenes"):
        d = _read_json(p)
        sid = d.get("id")
        if isinstance(sid, int):
            scenes[sid] = d

    props: dict[int, dict] = {}
    for p in _iter_json(root / "props"):
        d = _read_json(p)
        pid = d.get("id")
        if isinstance(pid, int):
            props[pid] = d

    assets: dict[str, dict] = {}
    for p in _iter_json(root / "assets"):
        d = _read_json(p)
        key = f"{d.get('type', 'asset')}_{d.get('id', p.stem)}"
        assets[key] = d

    # --- world 命名空间（若 printfilm 已扩展）
    world_blocks: dict[str, dict] = {}

    # --- episodes / shots
    ep_dir = root / "episodes"
    shots_dir = root / "shots"

    # 角色名集合，用于从描述里识别在场角色
    char_names = list(characters.keys())

    def _mentioned(desc: str) -> list[str]:
        return [n for n in char_names if n and n in (desc or "")]

    def _enum_names(desc, names):
        return [n for n in names if n and n in (desc or '')]

    def _enum(kind: str, v, where: str):
        got = norm_enum(kind, v)
        if got is None and v not in (None, ""):
            issues.warn(f"{where}: {kind}={v!r} 未识别，已忽略")
            if strict_enums:
                issues.error(f"{where}: 非法 {kind}={v!r}")
        return got

    # shot 文件优先；没有则回落 episodes/*-episode.json 的 segments
    shot_files = {p.stem: p for p in _iter_json(shots_dir)}
    episodes: list[EpisodeIR] = []

    ep_meta: dict[int, dict] = {}
    for p in sorted(ep_dir.glob("*-episode.json")):
        d = _read_json(p)
        ep_no = int(d.get("ep", 1))
        ep_meta[ep_no] = d

    if shot_files:
        grouped: dict[str, list[tuple[int, Path]]] = {}
        for stem, p in shot_files.items():
            m = re.match(r"(E\d+)", stem)
            ep_key = m.group(1) if m else "E01"
            d = _read_json(p)
            grouped.setdefault(ep_key, []).append((int(d.get("sort_order", 0)), p))

        for ep_no, (ep_key, items) in enumerate(sorted(grouped.items()), start=1):
            items.sort(key=lambda x: x[0])
            shots: list[ShotIR] = []
            t_cursor = 0.0
            for _, sp in items:
                sd = _read_json(sp)
                shots.append(_shot_from_printfilm(
                    sd, t_cursor, char_names, _enum, issues, world_blocks))
                dur = _shot_duration(sd)
                t_cursor += dur
            meta = ep_meta.get(ep_no, {})
            episodes.append(EpisodeIR(
                index=ep_no,
                title=meta.get("name", f"第{ep_no}集"),
                location=meta.get("location"),
                shots=shots,
            ))
    else:
        for ep_no, meta in sorted(ep_meta.items()):
            shots: list[ShotIR] = []
            t_cursor = 0.0
            for seg in meta.get("segments", []):
                sh = _segment_to_shot(seg, t_cursor, char_names, _enum, issues)
                shots.append(sh)
                t_cursor += sh.time_range.duration
            episodes.append(EpisodeIR(
                index=ep_no, title=meta.get("name", f"第{ep_no}集"),
                location=meta.get("location"), shots=shots))

    title = (project.get("project", {}) or {}).get("title") or root.name
    script = ScriptIR(
        title=title,
        characters=characters,
        locations={f"scene_{s.get('id')}": {"name": s.get("name"),
                                            "style": s.get("era", "ancient")}
                   for s in scenes.values()},
        episodes=episodes,
    )
    return LoadResult(script=script, issues=issues, assets=assets,
                      scenes=scenes, props=props, project=project,
                      world_blocks=world_blocks)


def _shot_duration(sd: dict) -> float:
    """时长：duration_sec > cuts[].seconds 求和 > text @duration > 默认 3s。"""
    if sd.get("duration_sec"):
        try:
            return float(sd["duration_sec"])
        except (TypeError, ValueError):
            pass
    cuts = sd.get("cuts") or []
    s = 0.0
    for c in cuts:
        try:
            s += float(c.get("seconds") or 0)
        except (TypeError, ValueError):
            pass
    if s > 0:
        return s
    tb = parse_text_block(sd.get("text", ""))
    if tb.get("duration_s"):
        return float(tb["duration_s"])
    return 3.0


def _shot_from_printfilm(
    sd: dict, start_s: float, char_names: list[str], enum_fn, issues: LoadIssues,
    world_blocks: dict,
) -> ShotIR:
    sid = sd.get("id", "")
    dur = _shot_duration(sd)
    cuts = sd.get("cuts") or []
    tb = parse_text_block(sd.get("text", ""))

    # world 命名空间：有则优先
    world = sd.get("world") or {}
    if world:
        world_blocks[sid] = world

    # 主 cut（多 cut 时取首镜定景别/机位，其余并入描述）
    primary = cuts[0] if cuts else {}
    size = enum_fn("shot_size", world.get("camera", {}).get("shot_size") or primary.get("size"),
                   f"{sid}.shot_size")
    move = enum_fn("camera_move",
                   (world.get("camera", {}).get("movement", {}) or {}).get("type")
                   or primary.get("camera"), f"{sid}.camera_move")
    angle = enum_fn("angle", world.get("camera", {}).get("angle"), f"{sid}.angle")

    narrations = tb.get("narrations") or []
    # cut 级 dialogue_ref → dialogues
    dlgs: list[DialogueIR] = []
    dlg_by_id = {d.get("id"): d for d in (sd.get("dialogues") or [])}
    for c in cuts:
        ref = c.get("dialogue_ref")
        d = dlg_by_id.get(ref)
        if d:
            dlgs.append(DialogueIR(
                id=d.get("id", f"dlg_{sid}"),
                speaker=d.get("speaker_id", d.get("speaker", "")),
                text=d.get("text", ""),
                emotion=enum_fn("expression", d.get("emotion"), f"{sid}.emotion"),
            ))
    # 【旁白·…】旁白：xxx 也进音轨
    for i, n in enumerate(narrations):
        spk = n.get("speaker") or n.get("kind") or "旁白"
        dlgs.append(DialogueIR(
            id=f"{sid}_narr_{i:02d}",
            speaker=spk,
            text=n.get("text", ""),
            emotion=enum_fn("expression", n.get("emotion"), f"{sid}.narr[{i}].emotion"),
        ))

    desc = primary.get("shot") or " ".join(
        s.get("text", "") for s in (tb.get("shots") or []) if s.get("text"))
    if not size:
        size = enum_fn("shot_size", _size_from_text(desc), f"{sid}.shot_size(text)")
    if not move:
        mm = _RE_MOVE_PREFIX.search(desc or "")
        if mm:
            move = enum_fn("camera_move", mm.group(1), f"{sid}.camera_move(text)")

    # 在场角色：world.actors > 描述里出现的角色名
    actors = world.get("actors") or []
    if actors:
        chars = [a.get("actor_id") or a.get("asset_key") for a in actors]
        chars = [c for c in chars if c]
    else:
        chars = [n for n in char_names if n and n in (desc or "")]

    # 动作：从画面描述里抽（移动/推门/仰望 等动词短语）
    acts: list[ActionIR] = []
    for s in (tb.get("shots") or []):
        t = (s.get("text") or "").strip()
        if not t:
            continue
        acts.append(ActionIR(
            actor=chars[0] if chars else "",
            action=t, action_kind="gesture",
        ))

    # 环境：world.environment > 顶层 weather/time_of_day
    env = world.get("environment") or {}
    mood = (world.get("lighting") or {}).get("mood")
    tod = env.get("time_of_day")
    weather = env.get("weather")

    return ShotIR(
        id=sid,
        index=int(sd.get("sort_order", 0)),
        time_range=TimeRange(start=start_s, end=start_s + dur),
        description=desc,
        shot_size=size,
        angle=angle,
        movement=move,
        composition=(world.get("camera", {}) or {}).get("composition"),
        characters=chars,
        props=[],
        location=sd.get("scene_id") or (f"scene_{sd.get('scene')}" if sd.get("scene") else None),
        time_of_day=enum_fn("time_of_day", tod, f"{sid}.time_of_day"),
        mood=enum_fn("mood", mood, f"{sid}.mood"),
        actions=acts,
        dialogues=dlgs,
    )


def _segment_to_shot(
    seg: dict, start_s: float, char_names: list[str], enum_fn, issues: LoadIssues
) -> ShotIR:
    """episodes/*-episode.json 的 segments[] → ShotIR（无 shots/ 目录时的回落）。"""
    fake = {
        "id": seg.get("id", "seg"),
        "sort_order": seg.get("sort_order", 0),
        "duration_sec": seg.get("duration_sec"),
        "cuts": seg.get("cuts") or [],
        "dialogues": seg.get("dialogues") or [],
        "text": seg.get("text", ""),
    }
    return _shot_from_printfilm(fake, start_s, char_names, enum_fn, issues, {})


def load_source(path: str | Path, **kw) -> LoadResult:
    """统一入口：目录走 printfilm 加载；单文件按扩展名分派。"""
    p = Path(path)
    if p.is_dir():
        return load_printfilm_project(p, **kw)
    if p.suffix.lower() != ".json":
        raise ValueError(f"暂不支持非 JSON 输入: {p.suffix}")
    # 单文件：判断是 shot 还是 episode
    d = _read_json(p)
    if "cuts" in d and "segments" in d:
        root = p.parent.parent
        return load_printfilm_project(root, **kw)
    if "cuts" in d and "episode" in d:
        root = p.parent.parent
        return load_printfilm_project(root, **kw)
    # 裸 ScriptIR / world_ir
    if "episodes" in d and "characters" in d:
        return LoadResult(script=ScriptIR.model_validate(d), issues=LoadIssues())
    raise ValueError(f"无法识别的 JSON 结构: {p.name}")
