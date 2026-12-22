"""ScriptIR → WorldIR 主编排。

本层只产出引擎无关的 WorldIR：不出现 /Game、bpy、Sequencer GUID。
"""
from __future__ import annotations
from fiction2world.shared.ir.common import AssetKey, Transform, new_id
from fiction2world.shared.ir.script.episode import ScriptIR
from fiction2world.shared.ir.world.actor import ActorIR; from fiction2world.shared.ir.world.camera import CameraIR; from fiction2world.shared.ir.world.sequence import SequenceIR; from fiction2world.shared.ir.common import Track; from fiction2world.shared.ir.world.sequence import WorldIR
from fiction2world.ir2world.context import TranslateContext
from fiction2world.ir2world.cinematography.shot_size import shot_size_to_camera
from fiction2world.ir2world.lighting.mood import mood_to_lights


def translate(script: ScriptIR, *, ctx: TranslateContext | None = None) -> WorldIR:
    ctx = ctx or TranslateContext()
    world = WorldIR(title=script.title)
    t_cursor = 0.0
    for ep in script.episodes:
        for shot in ep.shots:
            dur = shot.time_range.duration if shot.time_range.duration else 3.0
            cam_id = f"cam_sh{shot.index:03d}"
            cam = CameraIR(id=cam_id, transform=Transform())
            size = shot_size_to_camera(shot.shot_size)
            cam.lens_mm = size.get("lens_mm", cam.lens_mm)
            world.cameras.append(cam)
            for name in shot.characters:
                if name not in ctx.char_actor:
                    aid = ctx.next_id("actor")
                    ctx.char_actor[name] = aid
                    info = script.characters.get(name, {})
                    world.actors.append(ActorIR(id=aid, name=name,
                        asset=AssetKey(kind="characters", name=info.get("asset", name)),
                        transform=Transform()))
            tracks: list[Track] = []
            if shot.dialogues:
                from fiction2world.shared.ir.common import Keyframe
                d = shot.dialogues[0]
                # 说话人作为“看点”标签写入镜头切点；真正台词在 AudioIR/字幕轨道，
                # Track 只承载数值/布尔曲线，不放字符串（见 shared/ir/common.Track）
                tracks.append(Track(target=f"{cam_id}.focus_target", value_type="bool",
                                    keyframes=[Keyframe(time=0.0, value=1.0),
                                               Keyframe(time=max(dur, 0.0), value=1.0)]))
                ctx.notes.setdefault(cam_id, {})["talking_head"] = d.speaker
            seq = SequenceIR(id=f"seq_sh{shot.index:03d}", name=f"SH{shot.index:03d}",
                             time_range=shot.time_range, tracks=tracks)
            world.sequences.append(seq)
            lights = mood_to_lights(shot.mood or getattr(ep, "mood", None) or
                                    (script.locations.get(shot.location or "", {}) or {}).get("mood"))
            world.lights.extend(lights)
            t_cursor += dur
    return world
