"""程序化微动：呼吸/眨眼/重心微晃 → Track 列表（引擎无关）。
频率幅度见设计文档 7.6；时间单位秒（IR 落地前）。"""
from __future__ import annotations
from fiction2world.shared.ir.common import Keyframe, Track


def procedural_tracks(actor_id: str, duration_s: float,
                      cfg: dict | None = None) -> list[Track]:
    cfg = cfg or {}
    if duration_s <= 0:
        return []
    tracks: list[Track] = []
    if cfg.get("breathing", True):
        kfs = []
        t = 0.0
        while t <= duration_s:
            kfs.append(Keyframe(time=t, value=0.005 * (1 if int(t * 0.25 * 2) % 2 == 0 else -0.005)))
            t += 2.0
        if kfs:
            tracks.append(Track(target=f"{actor_id}.chest.breathe", value_type="float", keyframes=kfs))
    if cfg.get("blink", True):
        kfs, t = [], 2.4
        while t <= duration_s:
            kfs += [Keyframe(time=t, value=0.0), Keyframe(time=t + 0.09, value=1.0),
                    Keyframe(time=t + 0.18, value=0.0)]
            t += 2.4
        if kfs:
            tracks.append(Track(target=f"{actor_id}.face.blink", value_type="float", keyframes=kfs))
    if cfg.get("micro_sway", True):
        kfs, t = [], 0.0
        while t <= duration_s:
            kfs.append(Keyframe(time=t, value=0.006 * (1 if int(t * 0.3 * 2) % 2 == 0 else -0.006)))
            t += 1.67
        if kfs:
            tracks.append(Track(target=f"{actor_id}.root.sway", value_type="float", keyframes=kfs))
    return tracks
