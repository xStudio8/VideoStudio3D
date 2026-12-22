def render(adapter, cfg: dict) -> str:
    adapter.bridge.call("render.render", engine="BLENDER_EEVEE_NEXT",
                        filepath=cfg.get("out", "//out/blender/frame"))
    return str(cfg.get("out", "out/blender"))
