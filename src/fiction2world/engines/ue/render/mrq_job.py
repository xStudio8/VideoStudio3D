from __future__ import annotations


def submit(adapter, cfg: dict) -> str:
    adapter.bridge.call("mrq_render", **cfg)
    return str(cfg.get("out", "out/ue"))
