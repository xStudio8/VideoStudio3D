"""文本块/剧本 → ScriptIR 构件。printfilm 工程走 loader_impl，这里提供文本级解析。"""
from __future__ import annotations

import re
from fiction2world.script2ir.enums import norm_enum

_TAG = re.compile(r"[【\[]([^】\]]+)[】\]]")
_DUR = re.compile(r"@duration\s*:\s*(\d+(?:\.\d+)?)")
_SIZE_PREFIX = re.compile(r"^\s*(extreme_close_up|close_up|medium_close_up|medium_wide|"
                          r"wide|medium|extreme_wide|特写|近景|中景|全景|远景)[:：]\s*")


def parse_text_block(text: str) -> dict:
    """解析 printfilm cut/dialogue text：@duration:N、【画面·…】、【旁白·…】、景别前缀。"""
    out = {"duration_s": None, "tags": [], "narration": None, "picture": None,
           "speaker": None, "voice": None, "shot_size": None, "text": ""}
    if not text:
        return out
    m = _DUR.search(text)
    if m:
        out["duration_s"] = float(m.group(1))
    for t in _TAG.findall(text):
        out["tags"].append(t)
        parts = re.split(r"[·・:：]", t, maxsplit=2)
        head = parts[0].strip()
        if head in ("画面", "旁白") or head.startswith("旁白"):
            out["picture" if head == "画面" else "narration"] = parts[-1].strip()
            if head == "旁白" and len(parts) > 1:
                out["voice"] = parts[1].strip() if len(parts) > 2 else None
                out["speaker"] = "旁白"
        rest = parts[-1] if len(parts) > 1 else ""
        sz = norm_enum("shot_size", rest.split("：")[0].split(":")[0].strip(), default=None)
        if sz and not out["shot_size"]:
            out["shot_size"] = sz
    m = _SIZE_PREFIX.search(text)
    if m:
        out["shot_size"] = norm_enum("shot_size", m.group(1), default=None)
    out["text"] = _TAG.sub("", text).replace(f"@duration:{out['duration_s'] or ''}", "")
    return out


def parse(source):
    """source 为 loader_impl.LoadResult / ScriptIR / 文本，统一返回 ScriptIR。"""
    from fiction2world.shared.ir.script.episode import ScriptIR
    if isinstance(source, ScriptIR):
        return source
    if hasattr(source, "script"):
        return source.script
    ir = ScriptIR()
    if isinstance(source, str):
        d = parse_text_block(source)
        ir.title = d.get("narration") or "untitled"
    return ir
