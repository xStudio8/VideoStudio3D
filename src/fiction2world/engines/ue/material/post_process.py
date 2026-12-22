from __future__ import annotations


def apply_environment(adapter, env) -> None:
    if env is None:
        return
    adapter.bridge.call("set_sky", **(env.sky.model_dump() if getattr(env, "sky", None) else {}))
    adapter.bridge.call("set_fog", **(env.fog.model_dump() if getattr(env, "fog", None) else {}))
