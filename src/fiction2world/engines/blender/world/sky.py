def apply_sky(adapter, sky):
    if sky is None:
        return
    adapter.bridge.call("world_add", **(sky.model_dump() if hasattr(sky, "model_dump") else {}))
