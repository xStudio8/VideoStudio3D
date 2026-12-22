"""Track(秒) → F-Curve 关键帧(帧)。"""


def build_tracks(adapter, world_ir, handles):
    fps = adapter.capability.native_fps
    for seq in world_ir.sequences:
        adapter.bridge.call("action.action_add", name=seq.name or seq.id)
        for t in seq.tracks:
            frames = [(kf.t * fps, kf.value, kf.interpolation) for kf in t.keyframes]
            adapter.bridge.call("fcurve_insert", action=seq.id,
                                target=handles.get(t.target, t.target),
                                property=t.property, keyframes=frames)
