"""WorldIR.sequences → Sequencer 轨道。"""
from __future__ import annotations
from fiction2world.engines.ue.units.timebase import seconds_to_frames


def build_all(adapter, world_ir, handles) -> None:
    fps = adapter.capability.native_fps
    for seq in world_ir.sequences:
        adapter.bridge.call("create_sequence", name=seq.name or seq.id, fps=fps)
        for t in seq.tracks:
            frames = [(seconds_to_frames(kf.t, fps), kf.value) for kf in t.keyframes]
            adapter.bridge.call("add_track", sequence=seq.id, target=handles.get(t.target, t.target),
                                property=t.property, keyframes=frames, interpolation=t.interpolation)
