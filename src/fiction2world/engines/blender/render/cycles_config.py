def render(adapter, cfg: dict) -> str:
    adapter.bridge.call("render.render", engine="CYCLES", filepath=cfg.get("out", "//out/blender/frame"))
    return str(cfg.get("out", "out/blender"))
