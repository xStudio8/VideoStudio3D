def apply_fog(adapter, fog):
    if fog is None:
        return
    adapter.bridge.call("scene.add_volume_scatter", **(fog.model_dump() if hasattr(fog, "model_dump") else {}))
