"""口型：按台词字数估算视素权重轨（引擎无关）。
接真实配音后替换成音素时间轴，结构不变。"""
from __future__ import annotations
from fiction2world.shared.ir.common import Keyframe, Track

VISemeS = ["sil", "AA", "AE", "AH", "AO", "AW", "AY", "B", "CH", "D", "E", "EH",
           "ER", "EY", "F", "G", "HH", "IH", "IY", "JH", "K", "L", "M", "N",
           "NG", "OW", "OY", "P", "R", "S", "SH", "T", "TH", "UH", "UW", "V", "W", "Y", "Z"]


def lip_sync_track(actor_id: str, text: str, start_s: float, end_s: float) -> Track | None:
    if not text or end_s <= start_s:
        return None
    n = max(1, len([c for c in text if c.strip()]))
    per = (end_s - start_s) / n
    kfs: list[Keyframe] = []
    for i, ch in enumerate(text):
        if not ch.strip():
            continue
        t0 = start_s + i * per
        v = (ord(ch) % (len(VISemeS) - 1)) + 1
        kfs += [Keyframe(time=t0, value=0.0), Keyframe(time=t0 + per * 0.5, value=float(v)),
                Keyframe(time=t0 + per, value=0.0)]
    return Track(target=f"{actor_id}.face.viseme", value_type="float", keyframes=kfs) if kfs else None
